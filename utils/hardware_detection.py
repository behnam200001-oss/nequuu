import platform
import subprocess
import re
import psutil
import GPUtil
import cpuinfo

class HardwareDetector:
    def detect(self):
        """تشخیص کامل سخت‌افزار سیستم"""
        hardware_info = {
            'cpu': self._detect_cpu(),
            'memory': self._detect_memory(),
            'gpu': self._detect_gpu(),
            'os': self._detect_os()
        }
        
        return hardware_info
    
    def _detect_cpu(self):
        """تشخیص مشخصات CPU"""
        info = cpuinfo.get_cpu_info()
        
        return {
            'name': info.get('brand_raw', 'Unknown CPU'),
            'cores': psutil.cpu_count(logical=False),
            'threads': psutil.cpu_count(logical=True),
            'arch': info.get('arch', 'Unknown'),
            'bits': info.get('bits', 64),
            'hz': info.get('hz_actual', [0, 0])[0]
        }
    
    def _detect_memory(self):
        """تشخیص حافظه RAM"""
        mem = psutil.virtual_memory()
        
        return {
            'total': round(mem.total / (1024 ** 3), 2),
            'available': round(mem.available / (1024 ** 3), 2),
            'used': round(mem.used / (1024 ** 3), 2)
        }
    
    def _detect_gpu(self):
        """تشخیص کارت‌های گرافیک"""
        gpu_info = {
            'cuda': {'available': False, 'devices': []},
            'opencl': {'available': False, 'devices': []}
        }
        
        # تشخیص CUDA
        try:
            gpus = GPUtil.getGPUs()
            for gpu in gpus:
                gpu_info['cuda']['devices'].append({
                    'id': gpu.id,
                    'name': gpu.name,
                    'memory': gpu.memoryTotal,
                    'driver': 'CUDA'
                })
            
            if gpu_info['cuda']['devices']:
                gpu_info['cuda']['available'] = True
                
        except Exception as e:
            pass
        
        # تشخیص OpenCL
        try:
            import pyopencl as cl
            platforms = cl.get_platforms()
            for platform in platforms:
                devices = platform.get_devices()
                for device in devices:
                    if device.type == cl.device_type.GPU:
                        gpu_info['opencl']['devices'].append({
                            'name': device.name,
                            'vendor': device.vendor,
                            'memory': device.global_mem_size,
                            'driver': 'OpenCL'
                        })
            
            if gpu_info['opencl']['devices']:
                gpu_info['opencl']['available'] = True
                
        except Exception as e:
            pass
        
        return gpu_info
    
    def _detect_os(self):
        """تشخیص سیستم عامل"""
        return {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine()
        }