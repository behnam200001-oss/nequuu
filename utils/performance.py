import time
import psutil
import GPUtil
from datetime import datetime, timedelta

class PerformanceMonitor:
    def __init__(self):
        self.start_time = time.time()
        self.cpu_usage = []
        self.memory_usage = []
        self.gpu_usage = []
        self.keys_processed = 0
        self.found_count = 0
        
    def update(self, keys_processed_delta=0, found_delta=0):
        """به‌روزرسانی آمار عملکرد"""
        self.keys_processed += keys_processed_delta
        self.found_count += found_delta
        
        # نظارت بر CPU
        cpu_percent = psutil.cpu_percent()
        self.cpu_usage.append(cpu_percent)
        
        # نظارت بر حافظه
        memory_info = psutil.virtual_memory()
        self.memory_usage.append(memory_info.percent)
        
        # نظارت بر GPU (اگر موجود باشد)
        try:
            gpus = GPUtil.getGPUs()
            for gpu in gpus:
                self.gpu_usage.append({
                    'id': gpu.id,
                    'load': gpu.load,
                    'memory': gpu.memoryUtil
                })
        except:
            pass
        
        # حفظ تاریخچه معقول
        if len(self.cpu_usage) > 1000:
            self.cpu_usage = self.cpu_usage[-1000:]
        if len(self.memory_usage) > 1000:
            self.memory_usage = self.memory_usage[-1000:]
        if len(self.gpu_usage) > 1000:
            self.gpu_usage = self.gpu_usage[-1000:]
    
    def get_stats(self):
        """دریافت آمار فعلی عملکرد"""
        elapsed = time.time() - self.start_time
        
        if elapsed > 0:
            keys_per_second = self.keys_processed / elapsed
        else:
            keys_per_second = 0
        
        # محاسبه میانگین‌ها
        avg_cpu = sum(self.cpu_usage) / len(self.cpu_usage) if self.cpu_usage else 0
        avg_memory = sum(self.memory_usage) / len(self.memory_usage) if self.memory_usage else 0
        
        stats = {
            'elapsed_time': str(timedelta(seconds=int(elapsed))),
            'keys_processed': self.keys_processed,
            'keys_per_second': keys_per_second,
            'found_count': self.found_count,
            'avg_cpu_usage': avg_cpu,
            'avg_memory_usage': avg_memory,
            'gpu_usage': self.gpu_usage[-5:] if self.gpu_usage else []  # 5 نمونه آخر
        }
        
        return stats
    
    def estimate_time_remaining(self, total_keys=None):
        """تخمین زمان باقی‌مانده"""
        if self.keys_processed == 0:
            return "نامعلوم"
        
        elapsed = time.time() - self.start_time
        keys_per_second = self.keys_processed / elapsed
        
        if keys_per_second == 0:
            return "نامعلوم"
        
        if total_keys:
            remaining_keys = total_keys - self.keys_processed
            seconds_remaining = remaining_keys / keys_per_second
            return str(timedelta(seconds=int(seconds_remaining)))
        else:
            return "نامعلوم (تعداد کل کلیدها مشخص نیست)"
    
    def get_report(self, total_keys=None):
        """دریافت گزارش کامل عملکرد"""
        stats = self.get_stats()
        
        report = [
            "📊 گزارش عملکرد",
            f"   ⏱️  زمان سپری شده: {stats['elapsed_time']}",
            f"   🔑 کلیدهای پردازش شده: {stats['keys_processed']:,}",
            f"   🎯 آدرس‌های پیدا شده: {stats['found_count']}",
            f"   ⚡ سرعت: {stats['keys_per_second']:,.0f} کلید/ثانیه",
            f"   💻 استفاده از CPU: {stats['avg_cpu_usage']:.1f}%",
            f"   🧠 استفاده از حافظه: {stats['avg_memory_usage']:.1f}%",
        ]
        
        if total_keys:
            eta = self.estimate_time_remaining(total_keys)
            report.append(f"   🕐 زمان تخمینی باقی‌مانده: {eta}")
        
        # افزودن اطلاعات GPU اگر موجود باشد
        if stats['gpu_usage']:
            for i, gpu in enumerate(stats['gpu_usage']):
                report.append(f"   🎮 GPU {gpu['id']}: بار {gpu['load']*100:.1f}%, حافظه {gpu['memory']*100:.1f}%")
        
        return "\n".join(report)