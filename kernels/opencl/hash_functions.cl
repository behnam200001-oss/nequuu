#pragma OPENCL EXTENSION cl_khr_byte_addressable_store : enable

// ثابت‌های Keccak
constant ulong keccakf_rndc[24] = {
    0x0000000000000001UL, 0x0000000000008082UL, 0x800000000000808aUL,
    0x8000000080008000UL, 0x000000000000808bUL, 0x0000000080000001UL,
    0x8000000080008081UL, 0x8000000000008009UL, 0x000000000000008aUL,
    0x0000000000000088UL, 0x0000000080008009UL, 0x000000008000000aUL,
    0x000000008000808bUL, 0x800000000000008bUL, 0x8000000000008089UL,
    0x8000000000008003UL, 0x8000000000008002UL, 0x8000000000000080UL,
    0x000000000000800aUL, 0x800000008000000aUL, 0x8000000080008081UL,
    0x8000000000008080UL, 0x0000000080000001UL, 0x8000000080008008UL
};

// تابع چرخش بیتی
#define ROTL64(x, y) rotate(x, (ulong)y)

// تابع Keccak-f
void keccakf(ulong st[25]) {
    for (int round = 0; round < 24; round++) {
        // Theta
        ulong bc[5];
        for (int i = 0; i < 5; i++) {
            bc[i] = st[i] ^ st[i + 5] ^ st[i + 10] ^ st[i + 15] ^ st[i + 20];
        }
        
        for (int i = 0; i < 5; i++) {
            ulong t = bc[(i + 4) % 5] ^ ROTL64(bc[(i + 1) % 5], 1);
            for (int j = 0; j < 25; j += 5) {
                st[j + i] ^= t;
            }
        }
        
        // Rho and Pi
        ulong t = st[1];
        for (int i = 0; i < 24; i++) {
            int j = keccakf_piln[i];
            bc[0] = st[j];
            st[j] = ROTL64(t, keccakf_rotc[i]);
            t = bc[0];
        }
        
        // Chi
        for (int j = 0; j < 25; j += 5) {
            for (int i = 0; i < 5; i++) {
                bc[i] = st[j + i];
            }
            for (int i = 0; i < 5; i++) {
                st[j + i] ^= (~bc[(i + 1) % 5]) & bc[(i + 2) % 5];
            }
        }
        
        // Iota
        st[0] ^= keccakf_rndc[round];
    }
}

// کرنل Keccak-256
__kernel void keccak256_hash(
    __global const uchar* input,
    uint input_len,
    __global uchar* output,
    uint batch_size
) {
    uint idx = get_global_id(0);
    
    if (idx >= batch_size) {
        return;
    }
    
    ulong st[25] = {0};
    __global const uchar* data = input + idx * input_len;
    
    // کپی داده به state
    for (int i = 0; i < input_len; i++) {
        st[i / 8] |= (ulong)data[i] << (8 * (i % 8));
    }
    
    // Padding
    st[input_len / 8] |= (ulong)0x06 << (8 * (input_len % 8));
    st[16] ^= 0x8000000000000000UL;
    
    // اجرای تابع Keccak
    keccakf(st);
    
    // استخراج خروجی
    __global uchar* out = output + idx * 32;
    for (int i = 0; i < 4; i++) {
        ulong v = st[i];
        for (int j = 0; j < 8; j++) {
            out[i * 8 + j] = (v >> (j * 8)) & 0xFF;
        }
    }
}