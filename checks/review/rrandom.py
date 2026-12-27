"""R's default random numbers (Mersenne-Twister) in plain Python.

With this, the review can repeat R's set.seed(seed); runif(n) without R, and
check the draw that broke ties in the selection. It follows R's own seeding:
the seed is scrambled 50 times with a linear congruential step, which then
fills the 624 words of the generator's state.
"""

from __future__ import annotations

_N, _M = 624, 397
_MATRIX_A, _UPPER, _LOWER = 0x9908B0DF, 0x80000000, 0x7FFFFFFF
_I2_32M1 = 2.328306437080797e-10  # 1 / (2^32 - 1)


def _state_from_seed(seed: int) -> list[int]:
    s = seed & 0xFFFFFFFF
    for _ in range(50):
        s = (69069 * s + 1) & 0xFFFFFFFF
    words = []
    for _ in range(_N + 1):
        s = (69069 * s + 1) & 0xFFFFFFFF
        words.append(s)
    return words[1:]  # R keeps the position in the first word


def runif(seed: int, n: int) -> list[float]:
    """The same n numbers as set.seed(seed); runif(n) in R 3.6 or later."""
    mt = _state_from_seed(seed)
    mti = _N
    out = []
    for _ in range(n):
        if mti >= _N:
            for kk in range(_N):
                y = (mt[kk] & _UPPER) | (mt[(kk + 1) % _N] & _LOWER)
                mt[kk] = mt[(kk + _M) % _N] ^ (y >> 1) ^ (_MATRIX_A if y & 1 else 0)
            mti = 0
        y = mt[mti]
        mti += 1
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= y >> 18
        x = y * 2.3283064365386963e-10
        if x <= 0.0:
            x = 0.5 * _I2_32M1
        elif 1.0 - x <= 0.0:
            x = 1.0 - 0.5 * _I2_32M1
        out.append(x)
    return out
