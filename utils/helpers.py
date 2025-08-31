import hashlib
import base58
import bech32
from Crypto.Hash import keccak
from coincurve import PrivateKey

def sha256(data):
    """محاسبه SHA256 هش"""
    return hashlib.sha256(data).digest()

def ripemd160(data):
    """محاسبه RIPEMD-160 هش"""
    h = hashlib.new('ripemd160')
    h.update(data)
    return h.digest()

def hash160(data):
    """محاسه هش RIPEMD-160 از SHA256"""
    return ripemd160(sha256(data))

def keccak256(data):
    """محاسبه Keccak-256 هش"""
    k = keccak.new(digest_bits=256)
    k.update(data)
    return k.digest()

def private_key_to_public_key(private_key_bytes, compressed=True):
    """تبدیل کلید خصوصی به عمومی"""
    try:
        priv_key = PrivateKey(private_key_bytes)
        return priv_key.public_key.format(compressed=compressed)
    except Exception:
        return None

def public_key_to_address(public_key_bytes, addr_type='p2pkh'):
    """تبدیل کلید عمومی به آدرس"""
    if addr_type == 'p2pkh':
        # Bitcoin P2PKH
        h160 = hash160(public_key_bytes)
        return base58.b58encode_check(b'\x00' + h160).decode()
    
    elif addr_type == 'p2sh':
        # Bitcoin P2SH
        h160 = hash160(public_key_bytes)
        return base58.b58encode_check(b'\x05' + h160).decode()
    
    elif addr_type == 'p2wpkh':
        # Bitcoin Native Segwit
        h160 = hash160(public_key_bytes)
        return bech32.encode('bc', 0, h160)
    
    elif addr_type == 'evm':
        # EVM address
        if public_key_bytes[0] in [0x02, 0x03, 0x04]:
            public_key_bytes = public_key_bytes[1:]  # حذف prefix
        
        if len(public_key_bytes) == 64:
            # استخراج آدرس Ethereum از کلید عمومی
            keccak_hash = keccak256(public_key_bytes)
            address = '0x' + keccak_hash[-20:].hex()
            return address
    
    return None

def private_key_to_wif(private_key_bytes, compressed=True):
    """تبدیل کلید خصوصی به فرمت WIF"""
    # افزودن prefix شبکه اصلی
    extended_key = b'\x80' + private_key_bytes
    
    # افزودن suffix فشرده‌سازی اگر لازم باشد
    if compressed:
        extended_key += b'\x01'
    
    # محاسبه checksum
    first_sha = sha256(extended_key)
    second_sha = sha256(first_sha)
    checksum = second_sha[:4]
    
    # کدگذاری Base58
    return base58.b58encode(extended_key + checksum).decode()

def validate_address(address):
    """اعتبارسنجی آدرس Bitcoin یا EVM"""
    if address.startswith('1') or address.startswith('3'):
        # آدرس‌های Bitcoin Base58
        try:
            decoded = base58.b58decode_check(address)
            return len(decoded) == 21  # 1 byte prefix + 20 bytes hash
        except:
            return False
    
    elif address.startswith('bc1') or address.startswith('tb1'):
        # آدرس‌های Bitcoin Bech32
        try:
            hrp, data = bech32.bech32_decode(address)
            return hrp in ['bc', 'tb'] and data is not None
        except:
            return False
    
    elif address.startswith('0x') and len(address) == 42:
        # آدرس‌های EVM با prefix
        try:
            bytes.fromhex(address[2:])
            return True
        except:
            return False
    
    elif len(address) == 40:
        # آدرس‌های EVM بدون prefix
        try:
            bytes.fromhex(address)
            return True
        except:
            return False
    
    return False