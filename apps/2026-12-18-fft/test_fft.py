"""fft 的单元测试。"""

import math
import random
import unittest

from fft import (
    dft,
    fft,
    fftfreq,
    idft,
    ifft,
    is_power_of_two,
    magnitude,
    next_power_of_two,
    rfft,
    rfftfreq,
)


def assert_complex_close(tc, got, expected, tol=1e-9, msg=None):
    tc.assertEqual(len(got), len(expected), msg=msg)
    for i, (a, b) in enumerate(zip(got, expected)):
        tc.assertLess(
            abs(complex(a) - complex(b)),
            tol,
            msg=f"{msg or 'complex'} at index {i}: {a} vs {b}",
        )


class TestHelpers(unittest.TestCase):
    def test_next_power_of_two(self):
        cases = {0: 1, 1: 1, 2: 2, 3: 4, 5: 8, 7: 8, 8: 8, 9: 16, 1000: 1024}
        for value, want in cases.items():
            self.assertEqual(next_power_of_two(value), want)

    def test_is_power_of_two(self):
        for v in (1, 2, 4, 8, 16, 1024):
            self.assertTrue(is_power_of_two(v))
        for v in (0, 3, 5, 6, 7, 100):
            self.assertFalse(is_power_of_two(v))


class TestKnownSignals(unittest.TestCase):
    def test_constant_signal(self):
        # 常数序列：能量全部集中在直流 bin
        assert_complex_close(self, fft([1, 1, 1, 1]), [4, 0, 0, 0])

    def test_impulse(self):
        # 单位脉冲：平坦频谱
        assert_complex_close(self, fft([1, 0, 0, 0]), [1, 1, 1, 1])

    def test_cosine_spectrum(self):
        n = 8
        signal = [1.0 + math.cos(2 * math.pi * k / n) for k in range(n)]
        spec = fft(signal)
        mags = magnitude(spec)
        self.assertAlmostEqual(mags[0], 8.0, places=9)
        self.assertAlmostEqual(mags[1], 4.0, places=9)
        self.assertAlmostEqual(mags[7], 4.0, places=9)
        for k in (2, 3, 4, 5, 6):
            self.assertAlmostEqual(mags[k], 0.0, places=9)


class TestFFTMatchesDFT(unittest.TestCase):
    def test_power_of_two_lengths(self):
        rng = random.Random(20261218)
        for n in (1, 2, 4, 8, 16):
            x = [rng.random() + rng.random() * 1j for _ in range(n)]
            assert_complex_close(self, fft(x), dft(x), tol=1e-9,
                                 msg=f"n={n}")

    def test_real_input_accepted(self):
        x = [3, -1, 2, 0]
        assert_complex_close(self, fft(x), dft(x), tol=1e-9)


class TestPadding(unittest.TestCase):
    def test_non_power_of_two_length_padded(self):
        x = [1.0, 2.0, 3.0]
        spec = fft(x)
        self.assertEqual(len(spec), next_power_of_two(len(x)))
        # 与“手动补零后做 DFT”一致
        padded = x + [0.0]
        assert_complex_close(self, spec, dft(padded), tol=1e-9)

    def test_various_non_power_lengths(self):
        for n in (3, 5, 6, 7, 9, 13):
            x = [((k * 3) % 7) - 3 for k in range(n)]
            target = next_power_of_two(n)
            spec = fft(x)
            self.assertEqual(len(spec), target)
            assert_complex_close(
                self, spec, dft(x + [0] * (target - n)), tol=1e-9,
                msg=f"n={n}",
            )


class TestInverse(unittest.TestCase):
    def test_round_trip_power_of_two(self):
        rng = random.Random(777)
        for n in (2, 4, 8, 16):
            x = [rng.random() for _ in range(n)]
            assert_complex_close(self, ifft(fft(x)), x, tol=1e-9,
                                 msg=f"n={n}")

    def test_round_trip_with_padding(self):
        x = [1.5, -2.0, 3.25]
        recovered = ifft(fft(x))[: len(x)]
        assert_complex_close(self, recovered, x, tol=1e-9)

    def test_ifft_rejects_non_power_length(self):
        with self.assertRaises(ValueError):
            ifft([1 + 0j, 2 + 0j, 3 + 0j])


class TestProperties(unittest.TestCase):
    def test_parseval_energy_conservation(self):
        rng = random.Random(31415)
        x = [rng.random() for _ in range(16)]
        spec = fft(x)
        time_energy = sum(abs(v) ** 2 for v in x)
        freq_energy = sum(abs(v) ** 2 for v in spec) / len(spec)
        self.assertAlmostEqual(time_energy, freq_energy, places=9)

    def test_linearity(self):
        a = [1.0, 2.0, 0.0, -1.0]
        b = [0.5, -1.0, 2.0, 1.0]
        summed = [p + q for p, q in zip(fft(a), fft(b))]
        assert_complex_close(self, fft([p + q for p, q in zip(a, b)]),
                             summed, tol=1e-9)


class TestRfft(unittest.TestCase):
    def test_rfft_length_and_values(self):
        x = [1.0, -1.0, 2.0, 0.5, 3.0, -2.0, 0.0, 1.0]
        full = fft(x)
        half = rfft(x)
        self.assertEqual(len(half), len(x) // 2 + 1)
        assert_complex_close(self, half, full[: len(x) // 2 + 1])


class TestFrequencies(unittest.TestCase):
    def test_fftfreq_known(self):
        # Nyquist bin 取负号，与 numpy.fft.fftfreq 一致
        self.assertEqual(fftfreq(4), [0.0, 0.25, -0.5, -0.25])
        self.assertEqual(fftfreq(8, d=2.0),
                         [0.0, 0.0625, 0.125, 0.1875, -0.25,
                          -0.1875, -0.125, -0.0625])

    def test_rfftfreq_known(self):
        self.assertEqual(rfftfreq(8), [0.0, 0.125, 0.25, 0.375, 0.5])

    def test_invalid_spacing(self):
        with self.assertRaises(ValueError):
            fftfreq(8, d=0)
        with self.assertRaises(ValueError):
            rfftfreq(8, d=-1)


class TestEmptyInput(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(fft([]), [])
        self.assertEqual(ifft([]), [])
        self.assertEqual(dft([]), [])
        self.assertEqual(idft([]), [])
        self.assertEqual(fftfreq(0), [])
        self.assertEqual(rfftfreq(0), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
