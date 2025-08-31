#include <cstdint>

// تعاریف Keccak
#define KECCAK_ROUNDS 24

__constant__ static const uint64_t keccakf_rndc[24] = {
    0x0000000000000001, 0x0000000000008082, 0x800000000000808a,
    0x8000000080008000, 0x000000000000808b, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008a,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000a,
    0x000000008000808b, 0x800000000000008b, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800a, 0x800000008000000a, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008
};

__device__ void keccakf(uint64_t st[25]) {
    for (int round = 0; round < KECCAK_ROUNDS; round++) {
        // Theta step
        uint64_t bc[5];
        for (int i = 0; i < 5; i++) {
            bc[i] = st[i] ^ st[i + 5] ^ st[i + 10] ^ st[i + 15] ^ st[i + 20];
        }
        
        for (int i = 0; i < 5; i++) {
            uint64_t t = bc[(i + 4) % 5] ^ ROTL64(bc[(i + 1) % 5], 1);
            for (int j = 0; j < 25; j += 5) {
                st[j + i] ^= t;
            }
        }
        
        // Rho and Pi steps
        uint64_t t = st[1];
        for (int i = 0; i < 24; i++) {
            int j = keccakf_piln[i];
            bc[0] = st[j];
            st[j] = ROTL64(t, keccakf_rotc[i]);
            t = bc[0];
        }
        
        // Chi step
        for (int j = 0; j < 25; j += 5) {
            for (int i = 0; i < 5; i++) {
                bc[i] = st[j + i];
            }
            for (int i = 0; i < 5; i++) {
                st[j + i] ^= (~bc[(i + 1) % 5]) & bc[(i + 2) % 5];
            }
        }
        
        // Iota step
        st[0] ^= keccakf_rndc[round];
    }
}

extern "C" __global__ void keccak256(
    const uint8_t* input, 
    size_t input_len,
    uint8_t* output
) {
    int idx = blockIdx.x * blockDim.x + threadIdx.x;
    
    // هر thread پردازش خود را انجام می‌دهد
    uint64_t st[25] = {0};
    
    // کپی داده ورودی به state
    for (int i = 0; i < input_len; i++) {
        st[i / 8] |= (uint64_t)input[idx * input_len + i] << ((i % 8) * 8);
    }
    
    // Padding
    st[input_len / 8] |= 0x06ULL << ((input_len % 8) * 8);
    st[16] ^= 0x8000000000000000ULL;
    
    // اجرای تابع Keccak
    keccakf(st);
    
    // کپی خروجی
    for (int i = 0; i < 4; i++) {
        uint64_t val = st[i];
        for (int j = 0; j < 8; j++) {
            output[idx * 32 + i * 8 + j] = (val >> (j * 8)) & 0xFF;
        }
    }
}