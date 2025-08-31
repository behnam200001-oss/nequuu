import mmap
import bisect
import numpy as np
from pathlib import Path

class AddressDatabase:
    def __init__(self, address_file):
        self.address_file = address_file
        self.addresses = []
        self.hashes = []
        self.address_types = []
        self.sorted_hashes = None
        self._load_addresses()
    
    def _load_addresses(self):
        """بارگذاری آدرس‌ها از فایل"""
        print(f"📂 در حال بارگذاری آدرس‌ها از {self.address_file}...")
        
        try:
            with open(self.address_file, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    
                    # پردازش خط (فرمت: آدرس یا آدرس:نوع)
                    if ':' in line:
                        address, addr_type = line.split(':', 1)
                        address = address.strip()
                        addr_type = addr_type.strip().lower()
                    else:
                        address = line.strip()
                        addr_type = self._detect_address_type(address)
                    
                    # هش کردن آدرس
                    hash_bytes = self._address_to_hash(address, addr_type)
                    if hash_bytes:
                        self.addresses.append(address)
                        self.hashes.append(hash_bytes)
                        self.address_types.append(addr_type)
            
            # مرتب کردن برای جستجوی دودویی
            self._sort_hashes()
            print(f"✅ {len(self.addresses)} آدرس بارگذاری و مرتب شد")
            
        except FileNotFoundError:
            print(f"❌ فایل آدرس {self.address_file} یافت نشد")
            raise
    
    def _detect_address_type(self, address):
        """تشخیص خودکار نوع آدرس"""
        if address.startswith('1'):
            return 'p2pkh'
        elif address.startswith('3'):
            return 'p2sh'
        elif address.startswith('bc1') or address.startswith('tb1'):
            if len(address) < 50:
                return 'p2wpkh'
            else:
                return 'p2wsh'
        elif address.startswith('0x') and len(address) == 42:
            return 'evm'
        else:
            # سعی در تشخیص بر اساس طول
            if len(address) == 40:
                return 'evm'  # آدرس EVM بدون 0x
            else:
                return 'unknown'
    
    def _address_to_hash(self, address, addr_type):
        """تبدیل آدرس به هش باینری"""
        try:
            if addr_type in ['p2pkh', 'p2sh']:
                # آدرس‌های Bitcoin Base58
                import base58
                decoded = base58.b58decode_check(address)
                return decoded[1:]  # حذف prefix
                
            elif addr_type in ['p2wpkh', 'p2wsh']:
                # آدرس‌های Bech32
                import bech32
                hrp, data = bech32.bech32_decode(address)
                if hrp and data:
                    decoded = bech32.convertbits(data, 5, 8, False)
                    return bytes(decoded[1:])  # حذف version byte
                
            elif addr_type == 'evm':
                # آدرس‌های EVM (حذف 0x اگر وجود دارد)
                if address.startswith('0x'):
                    address = address[2:]
                return bytes.fromhex(address)
                
        except Exception as e:
            print(f"⚠️ خطا در پردازش آدرس {address}: {e}")
        
        return None
    
    def _sort_hashes(self):
        """مرتب کردن هش‌ها برای جستجوی سریع"""
        if not self.hashes:
            return
        
        # تبدیل به آرایه numpy برای عملکرد بهتر
        hash_array = np.array([np.frombuffer(h, dtype=np.uint8) for h in self.hashes])
        self.sorted_hashes = hash_array
        self.sorted_indices = np.lexsort(hash_array.T)
        self.sorted_hashes = hash_array[self.sorted_indices]
    
    def check_hash(self, target_hash):
        """بررسی وجود هش در پایگاه داده"""
        if not self.sorted_hashes.size:
            return -1
        
        # تبدیل هش هدف به فرمت مناسب برای مقایسه
        target_array = np.frombuffer(target_hash, dtype=np.uint8)
        
        # جستجوی دودویی
        idx = bisect.bisect_left(self.sorted_hashes, target_array)
        
        if idx < len(self.sorted_hashes) and np.array_equal(self.sorted_hashes[idx], target_array):
            return self.sorted_indices[idx]  # بازگشت اندیس اصلی
        return -1
    
    def get_address(self, index):
        """دریافت آدرس بر اساس اندیس"""
        if 0 <= index < len(self.addresses):
            return self.addresses[index], self.address_types[index]
        return None, None
    
    def get_count(self):
        """تعداد آدرس‌های بارگذاری شده"""
        return len(self.addresses)
    
    def get_hash160_array(self):
        """دریافت تمام هش‌ها به عنوان آرایه numpy"""
        return self.sorted_hashes
    
    def get_address_type(self, index):
        """دریافت نوع آدرس بر اساس اندیس"""
        if 0 <= index < len(self.address_types):
            return self.address_types[index]
        return 'unknown'