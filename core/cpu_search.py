import multiprocessing
import time
import numpy as np
from .base_searcher import BaseSearcher
from utils.helpers import (
    private_key_to_public_key,
    public_key_to_address,
    keccak256
)

class CPUSearcher(BaseSearcher):
    def __init__(self, args, address_db, reporter, hardware_info):
        super().__init__(args, address_db, reporter, hardware_info)
        self.setup_cpu()
        
    def setup_cpu(self):
        """راه‌اندازی محیط CPU"""
        print("🔧 راه‌اندازی CPU...")
        
        # استفاده از تمام هسته‌های موجود
        self.threads = min(multiprocessing.cpu_count(), 16)  # حداکثر 16 thread
        print(f"   استفاده از {self.threads} هسته پردازشی")
        
        # ایجاد pool برای پردازش موازی
        self.pool = multiprocessing.Pool(self.threads)
    
    def process_batch_cpu(self, private_keys_batch):
        """پردازش یک دسته کلید روی CPU"""
        results = []
        
        for private_key in private_keys_batch:
            # تولید آدرس‌های Bitcoin و EVM
            addresses = self.generate_addresses(private_key)
            
            # بررسی وجود آدرس در پایگاه داده
            for addr_type, address in addresses.items():
                if address:
                    hash_bytes = self.address_db._address_to_hash(address, addr_type)
                    if hash_bytes and self.address_db.check_hash(hash_bytes) != -1:
                        results.append((private_key, addr_type, address))
        
        return results
    
    def generate_addresses(self, private_key):
        """تولید آدرس‌های Bitcoin و EVM از کلید خصوصی"""
        addresses = {}
        
        try:
            # تولید کلید عمومی
            public_key_compressed = private_key_to_public_key(private_key, compressed=True)
            public_key_uncompressed = private_key_to_public_key(private_key, compressed=False)
            
            if public_key_compressed:
                # آدرس‌های Bitcoin
                addresses['p2pkh'] = public_key_to_address(public_key_compressed, 'p2pkh')
                addresses['p2sh'] = public_key_to_address(public_key_compressed, 'p2sh')
                addresses['p2wpkh'] = public_key_to_address(public_key_compressed, 'p2wpkh')
            
            if public_key_uncompressed:
                # آدرس EVM
                addresses['evm'] = public_key_to_address(public_key_uncompressed, 'evm')
                
        except Exception as e:
            print(f"⚠️ خطا در تولید آدرس: {e}")
        
        return addresses
    
    def search(self):
        """اجرای جستجو روی CPU"""
        found_count = 0
        
        # تولید دسته‌ای کلیدها
        key_generator = self.get_key_generator()
        batch_size = self.args.batch_size
        
        while True:
            try:
                # تولید دسته کلید
                private_keys_batch = []
                for _ in range(batch_size):
                    private_keys_batch.append(next(key_generator))
                
                # پردازش دسته کلیدها
                results = self.process_batch_cpu(private_keys_batch)
                
                # ذخیره نتایج
                for private_key, addr_type, address in results:
                    self.save_found_address(private_key, addr_type, address)
                    found_count += 1
                
                # به‌روزرسانی پیشرفت
                self.reporter.update(batch_size, len(results))
                
            except StopIteration:
                break
        
        return found_count