#!/usr/bin/env python3
import argparse
import time
import os
import sys
from pathlib import Path

# اضافه کردن مسیر ماژول‌ها
sys.path.append(str(Path(__file__).parent))

from core.cpu_search import CPUSearcher
from core.gpu_search import GPUSearcher
from core.address_db import AddressDatabase
from core.reporting import ProgressReporter
from utils.hardware_detection import HardwareDetector

def main():
    parser = argparse.ArgumentParser(description='High-performance Bitcoin and EVM address search')
    parser.add_argument('--mode', type=str, choices=['auto', 'cpu', 'gpu'], default='auto',
                        help='Selection mode (auto/cpu/gpu)')
    parser.add_argument('--start-key', type=str, default='1', help='Starting key in hex format')
    parser.add_argument('--end-key', type=str, help='Ending key in hex format')
    parser.add_argument('--step', type=int, default=1, help='Step size for key generation')
    parser.add_argument('--range-size', type=int, default=1000000, help='Size of range to search')
    parser.add_argument('--incremental', action='store_true', help='Use incremental key generation')
    parser.add_argument('--random', action='store_true', default=True, help='Use random key generation (default)')
    parser.add_argument('--evm', action='store_true', default=True, help='Search for EVM addresses (default)')
    parser.add_argument('--bitcoin', action='store_true', default=True, help='Search for Bitcoin addresses (default)')
    parser.add_argument('--batch-size', type=int, default=100000, help='Batch size for processing')
    parser.add_argument('--address-file', type=str, default='addresses.txt', help='File containing target addresses')
    parser.add_argument('--output-file', type=str, default='found.txt', help='File to save found addresses')
    parser.add_argument('--report-interval', type=int, default=5, help='Progress report interval in seconds')
    
    args = parser.parse_args()
    
    # تشخیص سخت‌افزار
    detector = HardwareDetector()
    hardware_info = detector.detect()
    
    print("🖥️  اطلاعات سخت‌افزاری شناسایی شده:")
    print(f"   CPU: {hardware_info['cpu']['name']} ({hardware_info['cpu']['cores']} cores)")
    print(f"   RAM: {hardware_info['memory']['total']} GB")
    
    if hardware_info['gpu']['cuda']['available']:
        print(f"   GPU: {hardware_info['gpu']['cuda']['devices'][0]['name']} (CUDA)")
    elif hardware_info['gpu']['opencl']['available']:
        print(f"   GPU: {hardware_info['gpu']['opencl']['devices'][0]['name']} (OpenCL)")
    else:
        print("   GPU: None detected")
    
    # انتخاب حالت اجرا
    if args.mode == 'auto':
        if hardware_info['gpu']['cuda']['available'] or hardware_info['gpu']['opencl']['available']:
            args.mode = 'gpu'
        else:
            args.mode = 'cpu'
    
    print(f"🔧 حالت اجرا: {args.mode.upper()}")
    
    # بارگذاری آدرس‌ها
    print("📁 در حال بارگذاری آدرس‌های هدف...")
    address_db = AddressDatabase(args.address_file)
    address_count = address_db.get_count()
    print(f"✅ {address_count} آدرس بارگذاری شد")
    
    # راه‌اندازی گزارش‌دهی
    reporter = ProgressReporter(args.report_interval)
    reporter.start()
    
    try:
        # راه‌اندازی موتور جستجو
        if args.mode == 'gpu':
            searcher = GPUSearcher(args, address_db, reporter, hardware_info)
        else:
            searcher = CPUSearcher(args, address_db, reporter, hardware_info)
        
        # شروع جستجو
        print("🚀 شروع جستجو...")
        start_time = time.time()
        
        found_count = searcher.search()
        
        elapsed = time.time() - start_time
        print(f"✅ جستجو завер شد! {found_count} آدرس پیدا شده در {elapsed:.2f} ثانیه")
        
    except KeyboardInterrupt:
        print("\n⏹️  جستجو توسط کاربر متوقف شد")
    except Exception as e:
        print(f"❌ خطا در حین جستجو: {e}")
        import traceback
        traceback.print_exc()
    finally:
        reporter.stop()
    
if __name__ == "__main__":
    main()