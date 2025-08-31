import numpy as np
import pyopencl as cl
import pycuda.autoinit
import pycuda.driver as cuda
from pycuda.compiler import SourceModule
import cupy as cp
import time
from .base_searcher import BaseSearcher

class GPUSearcher(BaseSearcher):
    def __init__(self, args, address_db, reporter, hardware_info):
        super().__init__(args, address_db, reporter, hardware_info)
        self.setup_gpu()
        
    def setup_gpu(self):
        """راه‌اندازی محیط GPU"""
        # اولویت‌بندی: CUDA سپس OpenCL
        if self.hardware_info['gpu']['cuda']['available']:
            self.setup_cuda()
        elif self.hardware_info['gpu']['opencl']['available']:
            self.setup_opencl()
        else:
            raise RuntimeError("No GPU available for search")
    
    def setup_cuda(self):
        """راه‌اندازی CUDA"""
        print("🔧 راه‌اندازی CUDA...")
        
        # انتخاب دستگاه
        cuda_devices = self.hardware_info['gpu']['cuda']['devices']
        if not cuda_devices:
            raise RuntimeError("No CUDA devices available")
            
        # استفاده از اولین دستگاه (می‌تواند بعداً گسترش یابد)
        self.device = cuda_devices[0]
        print(f"   استفاده از دستگاه: {self.device['name']}")
        
        # بارگذاری کرنل‌های CUDA
        self.load_cuda_kernels()
        
        # تخصیص حافظه روی GPU
        self.setup_cuda_memory()
    
    def load_cuda_kernels(self):
        """بارگذاری کرنل‌های CUDA"""
        kernel_path = Path(__file__).parent.parent / "kernels" / "cuda"
        
        # بارگذاری و کامپایل کرنل‌ها
        with open(kernel_path / "keccak.cu", "r") as f:
            keccak_code = f.read()
        
        with open(kernel_path / "secp256k1.cu", "r") as f:
            secp256k1_code = f.read()
        
        # کامپایل ماژول‌ها
        self.keccak_module = SourceModule(keccak_code)
        self.secp256k1_module = SourceModule(secp256k1_code)
        
        # گرفتن اشاره‌گر به توابع
        self.keccak256_func = self.keccak_module.get_function("keccak256")
        self.generate_key_func = self.secp256k1_module.get_function("generate_keypair")
    
    def setup_cuda_memory(self):
        """راه‌اندازی حافظه CUDA"""
        # تخصیص حافظه برای کلیدها و آدرس‌ها
        batch_size = self.args.batch_size
        
        # حافظه برای کلیدهای خصوصی
        self.d_private_keys = cuda.mem_alloc(batch_size * 32)
        
        # حافظه برای آدرس‌های تولید شده
        self.d_addresses = cuda.mem_alloc(batch_size * 20)  # 20 bytes for address
        
        # کپی آدرس‌های هدف به GPU
        target_addresses = self.address_db.get_hash160_array()
        self.d_target_addresses = cuda.mem_alloc(len(target_addresses) * 20)
        cuda.memcpy_htod(self.d_target_addresses, target_addresses)
        
        # ایجاد texture memory برای جستجوی سریع‌تر
        self.setup_texture_memory(target_addresses)
    
    def setup_texture_memory(self, addresses):
        """راه‌اندازی texture memory برای جستجوی سریع"""
        # مرتب کردن آدرس‌ها برای جستجوی دودویی
        sorted_addresses = np.sort(addresses.view(f'U{20}')).view(np.uint8).reshape(-1, 20)
        
        # اختصاص texture memory
        self.tex_targets = cuda.TextureReference()
        self.tex_targets.set_array(
            cuda.np_to_array(sorted_addresses, order='C'),
            allow_double_buffering=True
        )
    
    def search_batch_cuda(self, private_keys):
        """پردازش یک دسته کلید با CUDA"""
        batch_size = len(private_keys)
        
        # کپی کلیدها به GPU
        cuda.memcpy_htod(self.d_private_keys, private_keys)
        
        # محاسبه ابعاد بلوک و گرید
        block_size = 256
        grid_size = (batch_size + block_size - 1) // block_size
        
        # اجرای کرنل تولید کلید و آدرس
        self.generate_key_func(
            self.d_private_keys, self.d_addresses,
            np.int32(batch_size),
            block=(block_size, 1, 1), grid=(grid_size, 1)
        )
        
        # اجرای کرنل جستجو
        self.search_kernel(
            self.d_addresses, self.d_target_addresses,
            self.d_results, np.int32(batch_size),
            block=(block_size, 1, 1), grid=(grid_size, 1)
        )
        
        # کپی نتایج به CPU
        results = np.empty(batch_size, dtype=np.int32)
        cuda.memcpy_dtoh(results, self.d_results)
        
        return results
    
    def setup_opencl(self):
        """راه‌اندازی OpenCL"""
        print("🔧 راه‌اندازی OpenCL...")
        
        # پیدا کردن پلتفرم و دستگاه
        platforms = cl.get_platforms()
        devices = platforms[0].get_devices(device_type=cl.device_type.GPU)
        
        if not devices:
            raise RuntimeError("No OpenCL GPU devices available")
            
        self.ctx = cl.Context(devices=[devices[0]])
        self.queue = cl.CommandQueue(self.ctx)
        
        # بارگذاری کرنل‌های OpenCL
        self.load_opencl_kernels()
        
        # تخصیص حافظه
        self.setup_opencl_memory()
    
    def load_opencl_kernels(self):
        """بارگذاری کرنل‌های OpenCL"""
        kernel_path = Path(__file__).parent.parent / "kernels" / "opencl"
        
        with open(kernel_path / "keccak.cl", "r") as f:
            keccak_src = f.read()
        
        with open(kernel_path / "secp256k1.cl", "r") as f:
            secp256k1_src = f.read()
        
        # کامپایل برنامه
        program = cl.Program(self.ctx, keccak_src + secp256k1_src).build()
        
        # گرفتن کرنل‌ها
        self.keccak_kernel = program.keccak256
        self.generate_kernel = program.generate_keypair
        self.search_kernel = program.search_addresses
    
    def search(self):
        """اجرای جستجو روی GPU"""
        found_count = 0
        
        # تولید دسته‌ای کلیدها
        key_generator = self.get_key_generator()
        
        while True:
            try:
                # تولید دسته کلید
                private_keys_batch = []
                for _ in range(self.args.batch_size):
                    private_keys_batch.append(next(key_generator))
                
                # تبدیل به numpy array
                private_keys_np = np.array(private_keys_batch, dtype=np.uint8)
                
                # پردازش روی GPU
                if self.hardware_info['gpu']['cuda']['available']:
                    results = self.search_batch_cuda(private_keys_np)
                else:
                    results = self.search_batch_opencl(private_keys_np)
                
                # بررسی نتایج
                for i, result in enumerate(results):
                    if result != -1:
                        private_key = private_keys_batch[i]
                        address_type = self.address_db.get_address_type(result)
                        self.save_found_address(private_key, address_type)
                        found_count += 1
                
                # به‌روزرسانی پیشرفت
                self.reporter.update(self.args.batch_size, found_count)
                
            except StopIteration:
                break
        
        return found_count