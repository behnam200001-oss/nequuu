#!/usr/bin/env python3
import os
import sys
import platform
import subprocess
import importlib
import ctypes
import urllib.request
import zipfile
import tarfile
import time
from pathlib import Path

class SmartInstaller:
    def __init__(self):
        self.os_type = platform.system()
        self.arch = platform.machine()
        self.cuda_available = False
        self.opencl_available = False
        self.install_dir = Path(__file__).parent.absolute()
        self.requirements_file = self.install_dir / "requirements.txt"
        
    def check_admin_privileges(self):
        """بررسی دسترسی ادمین"""
        try:
            if self.os_type == "Windows":
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            else:
                return os.geteuid() == 0
        except:
            return False
            
    def run_command(self, command, check=True):
        """اجرای دستور با مدیریت خطا"""
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True)
            if check and result.returncode != 0:
                print(f"❌ خطا در اجرای دستور: {command}")
                print(f"خروجی خطا: {result.stderr}")
                return False
            return True
        except Exception as e:
            print(f"❌ استثناء در اجرای دستور {command}: {e}")
            return False
    
    def detect_hardware(self):
        """تشخیص هوشمند سخت‌افزار"""
        print("🔍 در حال تشخیص سخت‌افزار...")
        
        # ابتدا بررسی وجود requirements.txt
        if not self.requirements_file.exists():
            print("❌ فایل requirements.txt یافت نشد!")
            return False
        
        # تشخیص GPU
        try:
            # بررسی NVIDIA CUDA
            result = subprocess.run(['nvidia-smi'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode == 0:
                self.cuda_available = True
                print("✅ کارت گرافیک NVIDIA با پشتیبانی CUDA شناسایی شد")
                
                # بررسی نسخه CUDA
                try:
                    cuda_path = os.environ.get('CUDA_PATH', '')
                    if cuda_path:
                        print(f"✅ CUDA Toolkit نصب شده است: {cuda_path}")
                    else:
                        print("⚠️ CUDA Toolkit یافت نشد")
                except:
                    pass
            else:
                print("ℹ️ کارت گرافیک NVIDIA یافت نشد - نصب اجزای CPU انجام می‌شود")
                
        except FileNotFoundError:
            print("ℹ️ nvidia-smi یافت نشد - نصب اجزای CPU انجام می‌شود")
            
        # بررسی OpenCL
        try:
            result = subprocess.run(['clinfo'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if result.returncode == 0:
                self.opencl_available = True
                print("✅ پلتفرم OpenCL شناسایی شد")
            else:
                print("ℹ️ OpenCL یافت نشد")
        except FileNotFoundError:
            print("ℹ️ clinfo یافت نشد - نصب اجزای CPU انجام می‌شود")
    
    def install_basic_requirements(self):
        """نصب ابتدایی requirements.txt بدون وابستگی‌های GPU"""
        print("📦 در حال نصب ابتدایی requirements.txt...")
        
        # خواندن requirements.txt و فیلتر کردن بسته‌های مربوط به GPU
        basic_requirements = []
        gpu_requirements = ['pycuda', 'cupy', 'pyopencl']
        
        try:
            with open(self.requirements_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    # بررسی آیا این خط مربوط به GPU است
                    is_gpu_related = any(gpu_pkg in line.lower() for gpu_pkg in gpu_requirements)
                    
                    if not is_gpu_related:
                        basic_requirements.append(line)
                    else:
                        print(f"ℹ️ حذف موقت بسته مربوط به GPU: {line.split('==')[0]}")
            
            # نصب بسته‌های پایه
            if basic_requirements:
                print("🔄 در حال نصب بسته‌های پایه...")
                for req in basic_requirements:
                    if not self.run_command(f"{sys.executable} -m pip install {req}"):
                        print(f"⚠️ خطا در نصب {req}، ادامه فرآیند...")
            
            return True
            
        except Exception as e:
            print(f"❌ خطا در پردازش requirements.txt: {e}")
            return False
    
    def install_gpu_packages(self):
        """نصب هوشمند بسته‌های مرتبط با GPU"""
        if not self.cuda_available and not self.opencl_available:
            print("ℹ️ هیچ سخت‌افزار GPU یافت نشد - رد شدن نصب بسته‌های GPU")
            return True
        
        print("🔄 در حال نصب بسته‌های مرتبط با GPU...")
        
        # خواندن requirements.txt برای یافتن بسته‌های GPU
        gpu_requirements = []
        try:
            with open(self.requirements_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if any(pkg in line.lower() for pkg in ['pycuda', 'cupy', 'pyopencl']):
                        gpu_requirements.append(line)
        except Exception as e:
            print(f"❌ خطا در خواندن requirements.txt: {e}")
            return False
        
        # نصب انتخابی بسته‌های GPU
        success = True
        for req in gpu_requirements:
            req_name = req.split('==')[0].split('>')[0].split('<')[0].strip()
            
            # بررسی آیا این بسته باید نصب شود
            should_install = True
            if 'pycuda' in req_name.lower() and not self.cuda_available:
                print(f"ℹ️ رد شدن نصب {req_name} (نیاز به CUDA)")
                should_install = False
            elif 'pyopencl' in req_name.lower() and not self.opencl_available:
                print(f"ℹ️ رد شدن نصب {req_name} (نیاز به OpenCL)")
                should_install = False
            
            if should_install:
                print(f"📦 در حال نصب {req_name}...")
                if not self.run_command(f"{sys.executable} -m pip install {req}"):
                    print(f"⚠️ خطا در نصب {req_name}")
                    success = False
            else:
                print(f"ℹ️ نصب {req_name} رد شد (سخت‌افزار مناسب موجود نیست)")
        
        return success
    
    def setup_environment(self):
        """تنظیم محیط با توجه به سخت‌افزار موجود"""
        print("⚙️ در حال تنظیم محیط...")
        
        # ایجاد فایل پیکربندی
        config_content = f"""[hardware]
cuda_available = {self.cuda_available}
opencl_available = {self.opencl_available}
os_type = {self.os_type}
arch = {self.arch}

[paths]
install_dir = {self.install_dir}
python_executable = {sys.executable}
"""
        
        config_file = self.install_dir / "installer_config.ini"
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write(config_content)
        
        print("✅ تنظیمات محیط ذخیره شد")
    
    def create_requirements_backup(self):
        """ایجاد پشتیبان از requirements.txt"""
        import shutil
        backup_file = self.install_dir / "requirements_backup.txt"
        try:
            shutil.copy2(self.requirements_file, backup_file)
            print("✅ پشتیبان از requirements.txt ایجاد شد")
            return True
        except Exception as e:
            print(f"❌ خطا در ایجاد پشتیبان: {e}")
            return False
    
    def verify_installation(self):
        """بررسی صحت نصب"""
        print("🔍 در حال بررسی نصب...")
        
        # بررسی بسته‌های پایه
        base_packages = ['numpy', 'psutil', 'tqdm', 'pycryptodome']
        missing_packages = []
        
        for package in base_packages:
            try:
                importlib.import_module(package)
                print(f"✅ {package} نصب شده است")
            except ImportError:
                missing_packages.append(package)
                print(f"❌ {package} یافت نشد")
        
        if missing_packages:
            print(f"⚠️ برخی بسته‌ها یافت نشدند: {missing_packages}")
            return False
        
        return True
    
    def run(self):
        """اجرای اصلی نصب‌کننده"""
        print("=" * 60)
        print("🛠️  نصب‌کننده هوشمند Bitcoin/EVM Address Searcher")
        print("=" * 60)
        
        # بررسی وجود requirements.txt
        if not self.requirements_file.exists():
            print("❌ فایل requirements.txt یافت نشد!")
            print("لطفاً مطمئن شوید فایل requirements.txt در پوشه پروژه وجود دارد")
            return False
        
        # ایجاد پشتیبان
        self.create_requirements_backup()
        
        # تشخیص سخت‌افزار
        self.detect_hardware()
        
        # نصب ابتدایی requirements.txt (بدون بسته‌های GPU)
        if not self.install_basic_requirements():
            print("❌ خطا در نصب بسته‌های پایه")
            return False
        
        # نصب بسته‌های GPU (در صورت وجود سخت‌افزار)
        if not self.install_gpu_packages():
            print("⚠️ خطا در نصب برخی بسته‌های GPU - ادامه فرآیند...")
        
        # تنظیم محیط
        self.setup_environment()
        
        # بررسی نهایی
        self.verify_installation()
        
        print("=" * 60)
        print("✅ نصب با موفقیت تکمیل شد!")
        print("📖 برای شروع کار از دستور زیر استفاده کنید:")
        print("   python main.py --help")
        print("=" * 60)
        
        return True

if __name__ == "__main__":
    installer = SmartInstaller()
    success = installer.run()
    sys.exit(0 if success else 1)