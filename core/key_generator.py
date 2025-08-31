import secrets
import numpy as np
from Crypto.Random import random

class KeyGenerator:
    def __init__(self, args):
        self.args = args
        self.current_key = self._parse_key(args.start_key)
        self.end_key = self._parse_key(args.end_key) if args.end_key else None
        self.step = args.step
        self.range_size = args.range_size
        self.incremental = args.incremental
        self.random = args.random
        
    def _parse_key(self, key_str):
        """تبدیل کلید hex به integer"""
        if key_str.startswith('0x'):
            return int(key_str, 16)
        else:
            return int(key_str)
    
    def _int_to_bytes(self, n, length=32):
        """تبدیل integer به بایت‌ها"""
        return n.to_bytes(length, 'big')
    
    def generate_incremental(self):
        """تولید کلیدهای افزایشی"""
        while True:
            if self.end_key and self.current_key > self.end_key:
                break
                
            yield self._int_to_bytes(self.current_key)
            self.current_key += self.step
    
    def generate_random(self):
        """تولید کلیدهای تصادفی امن"""
        while True:
            yield secrets.randbits(256).to_bytes(32, 'big')
    
    def generate_range(self, start, size):
        """تولید یک محدوده از کلیدها"""
        for i in range(size):
            yield self._int_to_bytes(start + i * self.step)
    
    def get_generator(self):
        """دریافت مولد مناسب بر اساس تنظیمات"""
        if self.incremental:
            return self.generate_incremental()
        elif self.random:
            return self.generate_random()
        else:
            return self.generate_range(self.current_key, self.range_size)
    
    def generate_batch(self, batch_size):
        """تولید یک دسته از کلیدها"""
        batch = []
        generator = self.get_generator()
        
        for _ in range(batch_size):
            try:
                batch.append(next(generator))
            except StopIteration:
                break
        
        return batch