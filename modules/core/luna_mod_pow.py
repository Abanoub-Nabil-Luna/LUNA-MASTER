"""luna_mod_pow — أسّية نمطية سريعة.

تربيع متكرر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def mod_pow(base, exponent, modulus):
        "يحسب base^exponent mod modulus."
        base = int(base)
        exponent = int(exponent)
        modulus = int(modulus)
        if modulus <= 0:
                raise ValueError("modulus must be positive")
        if exponent < 0:
                raise ValueError("negative exponent unsupported")
        result = 1
        base %= modulus
        while exponent:
                if exponent & 1:
                        result = (result * base) % modulus
                base = (base * base) % modulus
                exponent >>= 1
        return result


def pow_mod_steps(base, exponent, modulus):
        "النتيجة مع عدد خطوات الضرب."
        base = int(base)
        exponent = int(exponent)
        modulus = int(modulus)
        if modulus <= 0:
                raise ValueError("modulus must be positive")
        result = 1
        multiplications = 0
        base %= modulus
        while exponent:
                if exponent & 1:
                        result = (result * base) % modulus
                        multiplications += 1
                base = (base * base) % modulus
                if exponent > 1:
                        multiplications += 1
                exponent >>= 1
        return result, multiplications


def is_probable_prime_fermat(n, rounds=8):
        "فحص فيرمات الاحتمالي (لأغراض تعليمية)."
        import random
        n = int(n)
        if n < 2:
                return False
        small_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
        for prime in small_primes:
                if n == prime:
                        return True
                if n % prime == 0:
                        return False
        for _ in range(max(1, int(rounds))):
                witness = random.randrange(2, n - 1)
                if mod_pow(witness, n - 1, n) != 1:
                        return False
        return True


def discrete_log_bruteforce(base, result, modulus):
        "أصغر أس يحقق base^k ≡ result (بحث خطي)."
        modulus = int(modulus)
        if modulus <= 0:
                raise ValueError("modulus must be positive")
        value = 1 % modulus
        for exponent in range(modulus):
                if value == result % modulus:
                        return exponent
                value = (value * base) % modulus
        return None


__all__ = ["mod_pow", "pow_mod_steps", "is_probable_prime_fermat", "discrete_log_bruteforce"]
