"""rsa.py — 零依赖教学版 RSA 公钥密码，仅使用 Python 标准库。

包含：Miller-Rabin 素性检测、素数生成、扩展欧几里得求模逆、密钥生成、
整数/字节加解密（textbook RSA，无填充）以及基于 SHA-256 的数字签名与验签。

注意：这是**教学实现**，没有 OAEP/PSS 等填充，密钥规模也偏小，
严禁直接用于生产环境；真实系统请使用经过审计的密码库（如 cryptography）。
"""
from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from typing import Optional, Tuple

DEFAULT_PUBLIC_EXPONENT = 65537
# 小素数表，用于快速筛掉明显合数
_SMALL_PRIMES = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47,
    53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
)


# ----------------------------------------------------------------------
# 数论工具
# ----------------------------------------------------------------------
def gcd(a: int, b: int) -> int:
    """最大公约数（欧几里得算法）。"""
    a, b = abs(a), abs(b)
    while b:
        a, b = b, a % b
    return a


def extended_gcd(a: int, b: int) -> Tuple[int, int, int]:
    """返回 (g, x, y)，满足 g = gcd(a,b) = a*x + b*y。"""
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
        old_t, t = t, old_t - quotient * t
    return old_r, old_s, old_t


def mod_inverse(value: int, modulus: int) -> int:
    """求 value 在模 modulus 下的乘法逆元；不存在时抛出 ``ValueError``。"""
    g, x, _ = extended_gcd(value % modulus, modulus)
    if g != 1:
        raise ValueError(
            f"no modular inverse: gcd({value}, {modulus}) = {g} != 1"
        )
    return x % modulus


def is_prime(number: int, rounds: int = 20,
             rng: Optional[random.Random] = None) -> bool:
    """Miller-Rabin 素性检测。

    对小素数与小合数先做试除，再进行 ``rounds`` 轮随机基检测。
    合数通过全部轮次的概率至多为 4^-rounds。
    """
    if number < 2:
        return False
    for prime in _SMALL_PRIMES:
        if number == prime:
            return True
        if number % prime == 0:
            return False

    # number - 1 = d * 2^s，其中 d 为奇数
    d = number - 1
    s = 0
    while d % 2 == 0:
        s += 1
        d //= 2

    rng = rng or random.Random()
    for _ in range(rounds):
        base = rng.randrange(2, number - 1)
        x = pow(base, d, number)
        if x == 1 or x == number - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, number)
            if x == number - 1:
                break
        else:
            return False
    return True


def generate_prime(bits: int, rng: random.Random) -> int:
    """生成一个指定位数的（概率）素数，固定 rng 时结果可复现。"""
    if bits < 8:
        raise ValueError("bits must be at least 8 for a usable prime")
    low = 1 << (bits - 1)
    high = (1 << bits) - 1
    while True:
        candidate = rng.randrange(low, high + 1) | 1  # 强制奇数
        if is_prime(candidate, rng=rng):
            return candidate


# ----------------------------------------------------------------------
# 密钥与加解密
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class PublicKey:
    n: int
    e: int

    @property
    def byte_length(self) -> int:
        return (self.n.bit_length() + 7) // 8


@dataclass(frozen=True)
class PrivateKey:
    n: int
    d: int
    p: int
    q: int

    @property
    def byte_length(self) -> int:
        return (self.n.bit_length() + 7) // 8


def generate_keypair(
    bits: int = 64,
    public_exponent: int = DEFAULT_PUBLIC_EXPONENT,
    random_state: Optional[int] = None,
) -> Tuple[PublicKey, PrivateKey]:
    """生成 RSA 密钥对。

    每个素数约 ``bits`` 位，故模数 n 约 2*bits 位；会重新挑选直到
    公钥指数与 φ(n) 互素、且 p != q。
    """
    if bits < 16:
        raise ValueError("bits must be at least 16")
    if public_exponent < 3 or public_exponent % 2 == 0:
        raise ValueError("public_exponent must be an odd integer >= 3")

    rng = random.Random(random_state)
    while True:
        p = generate_prime(bits, rng)
        q = generate_prime(bits, rng)
        if p == q:
            continue
        n = p * q
        phi = (p - 1) * (q - 1)
        if gcd(public_exponent, phi) != 1:
            continue
        d = mod_inverse(public_exponent, phi)
        return PublicKey(n, public_exponent), PrivateKey(n, d, p, q)


def encrypt_int(message: int, public_key: PublicKey) -> int:
    """RSA 公钥加密一个非负整数；message 必须小于模数 n。"""
    if message < 0:
        raise ValueError("message must be non-negative")
    if message >= public_key.n:
        raise ValueError("message is larger than modulus n; split or use bigger key")
    return pow(message, public_key.e, public_key.n)


def decrypt_int(ciphertext: int, private_key: PrivateKey) -> int:
    """RSA 私钥解密一个整数密文。"""
    if not 0 <= ciphertext < private_key.n:
        raise ValueError("ciphertext outside modulus range")
    return pow(ciphertext, private_key.d, private_key.n)


def encrypt_bytes(message: bytes, public_key: PublicKey) -> bytes:
    """把字节消息转为整数后做单块 textbook RSA 加密，输出固定 n 字节长密文。"""
    if not message:
        raise ValueError("message must not be empty")
    value = int.from_bytes(message, "big")
    if value >= public_key.n:
        raise ValueError("message too long for single-block textbook RSA")
    encrypted = pow(value, public_key.e, public_key.n)
    return encrypted.to_bytes(public_key.byte_length, "big")


def decrypt_bytes(ciphertext: bytes, private_key: PrivateKey) -> bytes:
    """解密 :func:`encrypt_bytes` 产生的单块密文，返回原始字节。

    由于整数化不携带长度信息，结果会去掉前导零；因此**不以 ``\\x00`` 开头**的
    消息可严格往返，需要保留前导零的定长块场景请改用整数接口自行处理填充。
    """
    value = int.from_bytes(ciphertext, "big")
    if value >= private_key.n:
        raise ValueError("ciphertext outside modulus range")
    decrypted = pow(value, private_key.d, private_key.n)
    return decrypted.to_bytes(
        (decrypted.bit_length() + 7) // 8 or 1, "big"
    )


# ----------------------------------------------------------------------
# 数字签名（SHA-256 + textbook RSA）
# ----------------------------------------------------------------------
def sign(message: bytes, private_key: PrivateKey) -> int:
    """对消息的 SHA-256 摘要做私钥变换，返回签名整数。"""
    digest = hashlib.sha256(message).digest()
    digest_value = int.from_bytes(digest, "big")
    if digest_value >= private_key.n:
        raise ValueError("key too small to sign SHA-256 digest; use more bits")
    return pow(digest_value, private_key.d, private_key.n)


def verify(message: bytes, signature: int, public_key: PublicKey) -> bool:
    """验签：用公钥恢复摘要并与消息的实际 SHA-256 摘要比对。"""
    if not 0 <= signature < public_key.n:
        return False
    recovered = pow(signature, public_key.e, public_key.n)
    expected = int.from_bytes(hashlib.sha256(message).digest(), "big")
    return recovered == expected
