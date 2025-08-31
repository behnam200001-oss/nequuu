import os
import time
from abc import ABC, abstractmethod
from .key_generator import KeyGenerator

class BaseSearcher(ABC):
    def __init__(self, args, address_db, reporter, hardware_info):
        self.args = args
        self.address_db = address_db
        self.reporter = reporter
        self.hardware_info = hardware_info
        
    def get_key_generator(self):
        """دریافت مولد کلید بر اساس تنظیمات"""
        return KeyGenerator(self.args).get_generator()
    
    def save_found_address(self, private_key, addr_type, address=None):
        """ذخیره آدرس پیدا شده"""
        if address is None:
            # اگر آدرس ارائه نشده، آن را تولید کن
            from utils.helpers import (
                private_key_to_public_key,
                public_key_to_address
            )
            
            public_key = private_key_to_public_key(private_key, compressed=True)
            address = public_key_to_address(public_key, addr_type)
        
        # ذخیره در فایل
        with open(self.args.output_file, 'a') as f:
            wif = self.private_key_to_wif(private_key)
            f.write(f"Address: {address}\n")
            f.write(f"Type: {addr_type}\n")
            f.write(f"Private Key: {private_key.hex()}\n")
            f.write(f"WIF: {wif}\n")
            f.write("-" * 50 + "\n")
        
        print(f"🎯 آدرس پیدا شد: {address} (نوع: {addr_type})")
    
    def private_key_to_wif(self, private_key):
        """تبدیل کلید خصوصی به فرمت WIF"""
        from utils.helpers import private_key_to_wif
        return private_key_to_wif(private_key, compressed=True)
    
    @abstractmethod
    def setup(self):
        """راه‌اندازی محیط جستجو"""
        pass
    
    @abstractmethod
    def search(self):
        """اجرای جستجو"""
        pass