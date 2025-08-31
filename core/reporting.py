import time
import threading
from datetime import datetime, timedelta
from tqdm import tqdm

class ProgressReporter:
    def __init__(self, interval=5):
        self.interval = interval
        self.lock = threading.Lock()
        self.running = False
        self.thread = None
        
        # آمار
        self.total_checked = 0
        self.total_found = 0
        self.start_time = None
        self.last_update_time = None
        self.last_update_count = 0
        
        # نوار پیشرفت
        self.pbar = None
    
    def start(self):
        """شروع گزارش‌دهی"""
        self.running = True
        self.start_time = time.time()
        self.last_update_time = self.start_time
        
        # ایجاد نوار پیشرفت
        self.pbar = tqdm(
            desc="🔍 جستجوی آدرس", 
            unit=" keys", 
            unit_scale=True,
            dynamic_ncols=True
        )
        
        # شروع thread برای گزارش‌دهی دوره‌ای
        self.thread = threading.Thread(target=self._report_loop, daemon=True)
        self.thread.start()
    
    def stop(self):
        """توقف گزارش‌دهی"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        
        if self.pbar:
            self.pbar.close()
        
        # چاپ گزارش نهایی
        self._print_final_report()
    
    def update(self, checked, found=0):
        """به‌روزرسانی آمار"""
        with self.lock:
            self.total_checked += checked
            self.total_found += found
            if self.pbar:
                self.pbar.update(checked)
                self.pbar.set_postfix(found=self.total_found)
    
    def _report_loop(self):
        """حلقه گزارش‌دهی دوره‌ای"""
        while self.running:
            time.sleep(self.interval)
            self._print_progress_report()
    
    def _print_progress_report(self):
        """چاپ گزارش پیشرفت"""
        with self.lock:
            now = time.time()
            elapsed = now - self.start_time
            current_count = self.total_checked
            
            # محاسبه سرعت
            time_since_last = now - self.last_update_time
            keys_since_last = current_count - self.last_update_count
            
            if time_since_last > 0:
                current_speed = keys_since_last / time_since_last
                avg_speed = current_count / elapsed
            else:
                current_speed = 0
                avg_speed = 0
            
            # تخمین زمان باقی‌مانده (اگر سرعت مثبت باشد)
            if avg_speed > 0:
                eta_seconds = (self.estimated_total - current_count) / avg_speed
                eta_str = str(timedelta(seconds=int(eta_seconds)))
            else:
                eta_str = "نامعلوم"
            
            # به‌روزرسانی زمان آخرین گزارش
            self.last_update_time = now
            self.last_update_count = current_count
            
            # چاپ گزارش
            report_lines = [
                "=" * 60,
                f"📊 گزارش پیشرفت - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                f"   ✅ کلیدهای بررسی شده: {current_count:,}",
                f"   🎯 آدرس‌های پیدا شده: {self.total_found}",
                f"   ⚡ سرعت جستجو: {current_speed:,.0f} key/s (کنونی) - {avg_speed:,.0f} key/s (میانگین)",
                f"   ⏱️  زمان سپری شده: {str(timedelta(seconds=int(elapsed)))}",
                f"   🕐 زمان تخمینی باقی‌مانده: {eta_str}",
                "=" * 60
            ]
            
            # پاک کردن خطوط قبلی و چاپ گزارش جدید
            if self.pbar:
                self.pbar.write("\n".join(report_lines))
    
    def _print_final_report(self):
        """چاپ گزارش نهایی"""
        elapsed = time.time() - self.start_time
        
        report_lines = [
            "=" * 60,
            "🏁 نتیجه نهایی جستجو",
            f"   📊 کلیدهای بررسی شده: {self.total_checked:,}",
            f"   🎯 آدرس‌های پیدا شده: {self.total_found}",
            f"   ⚡ میانگین سرعت: {self.total_checked/elapsed:,.0f} key/s",
            f"   ⏱️  زمان کل: {str(timedelta(seconds=int(elapsed)))}",
            "=" * 60
        ]
        
        print("\n" + "\n".join(report_lines))