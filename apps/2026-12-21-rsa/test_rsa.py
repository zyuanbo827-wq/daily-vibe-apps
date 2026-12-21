"""test_rsa.py — rsa.py 的 unittest 覆盖，仅用标准库。

运行：python -m unittest test_rsa -v
"""
import random
import unittest

from rsa import (
    DEFAULT_PUBLIC_EXPONENT,
    PrivateKey,
    PublicKey,
    decrypt_bytes,
    decrypt_int,
    encrypt_bytes,
    encrypt_int,
    extended_gcd,
    generate_keypair,
    generate_prime,
    gcd,
    is_prime,
    mod_inverse,
    sign,
    verify,
)

# 维基百科 RSA 词条的教科书参数：p=61, q=53, n=3233, phi=3120, e=17, d=2753
GOLDEN_PUB = PublicKey(3233, 17)
GOLDEN_PRIV = PrivateKey(3233, 2753, 61, 53)


class TestNumberTheory(unittest.TestCase):
    def test_gcd(self):
        self.assertEqual(gcd(54, 24), 6)
        self.assertEqual(gcd(17, 3120), 1)

    def test_extended_gcd_identity(self):
        g, x, y = extended_gcd(35, 15)
        self.assertEqual(g, 5)
        self.assertEqual(35 * x + 15 * y, 5)

    def test_mod_inverse_roundtrip(self):
        inverse = mod_inverse(17, 3120)
        self.assertEqual(inverse, 2753)
        self.assertEqual((17 * inverse) % 3120, 1)

    def test_mod_inverse_no_solution(self):
        with self.assertRaises(ValueError):
            mod_inverse(6, 9)

    def test_known_primes(self):
        for prime in (2, 3, 5, 97, 101, 7919):
            self.assertTrue(is_prime(prime), prime)

    def test_composites_and_carmichael(self):
        for composite in (0, 1, 4, 100, 1000):
            self.assertFalse(is_prime(composite), composite)
        # 561 是最小的卡迈克尔数，Miller-Rabin 必须正确判为合数
        self.assertFalse(is_prime(561, rng=random.Random(1)))

    def test_mersenne_prime(self):
        mersenne = (1 << 61) - 1  # 已知梅森素数
        self.assertTrue(is_prime(mersenne, rng=random.Random(2)))

    def test_generate_prime(self):
        rng = random.Random(42)
        prime = generate_prime(64, rng)
        self.assertEqual(prime.bit_length(), 64)
        self.assertTrue(is_prime(prime))

    def test_generate_prime_too_small(self):
        with self.assertRaises(ValueError):
            generate_prime(4, random.Random(0))


class TestGoldenTextbookVector(unittest.TestCase):
    def test_known_encryption_vector(self):
        self.assertEqual(encrypt_int(65, GOLDEN_PUB), 2790)

    def test_known_decryption_vector(self):
        self.assertEqual(decrypt_int(2790, GOLDEN_PRIV), 65)

    def test_golden_roundtrip(self):
        for message in (2, 65, 100, 2000, 3232):
            cipher = encrypt_int(message, GOLDEN_PUB)
            self.assertEqual(decrypt_int(cipher, GOLDEN_PRIV), message)


class TestKeyGeneration(unittest.TestCase):
    def test_keypair_structure(self):
        pub, priv = generate_keypair(bits=64, random_state=7)
        self.assertEqual(pub.n, priv.p * priv.q)
        phi = (priv.p - 1) * (priv.q - 1)
        self.assertEqual((pub.e * priv.d) % phi, 1)
        self.assertNotEqual(priv.p, priv.q)
        self.assertEqual(pub.e, DEFAULT_PUBLIC_EXPONENT)

    def test_invalid_arguments(self):
        with self.assertRaises(ValueError):
            generate_keypair(bits=8)
        with self.assertRaises(ValueError):
            generate_keypair(public_exponent=8)

    def test_deterministic_same_seed(self):
        pair_a = generate_keypair(bits=64, random_state=11)
        pair_b = generate_keypair(bits=64, random_state=11)
        self.assertEqual(pair_a, pair_b)


class TestEncryptDecrypt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub, cls.priv = generate_keypair(bits=64, random_state=3)

    def test_int_roundtrip_many_messages(self):
        for message in (0, 1, 2, 12345, self.pub.n - 1):
            cipher = encrypt_int(message, self.pub)
            self.assertEqual(decrypt_int(cipher, self.priv), message)

    def test_message_out_of_range(self):
        with self.assertRaises(ValueError):
            encrypt_int(self.pub.n, self.pub)

    def test_negative_message(self):
        with self.assertRaises(ValueError):
            encrypt_int(-1, self.pub)

    def test_ciphertext_out_of_range(self):
        with self.assertRaises(ValueError):
            decrypt_int(self.priv.n, self.priv)

    def test_bytes_roundtrip(self):
        # 整数化不保留前导零，故使用不以 \x00 开头的消息
        for message in (b"a", b"hello rsa", b"\x01\x02\xff"):
            cipher = encrypt_bytes(message, self.pub)
            self.assertEqual(decrypt_bytes(cipher, self.priv), message)

    def test_bytes_too_long(self):
        long_message = b"x" * (self.pub.byte_length + 2)
        with self.assertRaises(ValueError):
            encrypt_bytes(long_message, self.pub)

    def test_empty_bytes(self):
        with self.assertRaises(ValueError):
            encrypt_bytes(b"", self.pub)

    def test_ciphertext_blob_length(self):
        cipher = encrypt_bytes(b"ab", self.pub)
        self.assertEqual(len(cipher), self.pub.byte_length)


class TestSignature(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # SHA-256 摘要为 256 位，需要约 512 位模数，故每个素数取 256 位
        cls.pub, cls.priv = generate_keypair(bits=256, random_state=5)

    def test_sign_and_verify(self):
        message = b"authorized transaction #42"
        signature = sign(message, self.priv)
        self.assertTrue(verify(message, signature, self.pub))

    def test_tampered_message_fails(self):
        signature = sign(b"original", self.priv)
        self.assertFalse(verify(b"tampered", signature, self.pub))

    def test_bad_signature_fails(self):
        self.assertFalse(verify(b"anything", 12345, self.pub))
        self.assertFalse(verify(b"anything", self.pub.n, self.pub))


class TestKeyIsolation(unittest.TestCase):
    def test_other_key_cannot_decrypt(self):
        pub_a, priv_a = generate_keypair(bits=64, random_state=1)
        _, priv_b = generate_keypair(bits=64, random_state=2)
        cipher = encrypt_int(777, pub_a)
        # 跨密钥不兼容：密文可能超出 B 的模数而报错，即便能解也不会得到原文
        try:
            wrong = decrypt_int(cipher, priv_b)
        except ValueError:
            wrong = None
        self.assertNotEqual(wrong, 777)
        # 正确私钥仍可还原
        self.assertEqual(decrypt_int(cipher, priv_a), 777)


if __name__ == "__main__":
    unittest.main()
