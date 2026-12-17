"""luna_extended_gcd — قسّم موسّع ومعكوسات.

بِزو ومعادلات خطية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def extended_gcd(a, b):
        "يعيد (g, x, y) بحيث ax + by = g."
        a = int(a)
        b = int(b)
        old_r, r = a, b
        old_s, s = 1, 0
        old_t, t = 0, 1
        while r != 0:
                quotient = old_r // r
                old_r, r = r, old_r - quotient * r
                old_s, s = s, old_s - quotient * s
                old_t, t = t, old_t - quotient * t
        return old_r, old_s, old_t


def gcd_of(a, b):
        "مضاعف مشترك أكبر بإشارة موجبة."
        g, _x, _y = extended_gcd(a, b)
        return abs(g)


def modular_inverse(a, m):
        "معكوس a قسمة m (gcd=1)."
        m = int(m)
        if m <= 0:
                raise ValueError("modulus must be positive")
        g, x, _y = extended_gcd(a % m, m)
        if g != 1:
                raise ValueError("inverse does not exist")
        return x % m


def solve_linear_congruence(a, b, m):
        "يحل ax ≡ b (mod m) ويرجع حلاً أصغر أو None."
        m = int(m)
        if m <= 0:
                raise ValueError("modulus must be positive")
        g, x, _y = extended_gcd(a % m, m)
        if b % g != 0:
                return None
        step = m // g
        return ((x * (b // g)) % m + m) % m


def diophantine(a, b, c):
        "يحل ax + by = c أو None."
        g, x, y = extended_gcd(a, b)
        if c % g != 0:
                return None
        factor = c // g
        return (x * factor, y * factor)


def coprime_pair(a, b):
        "فحص توافق عبر gcd."
        return gcd_of(a, b) == 1


__all__ = ["extended_gcd", "gcd_of", "modular_inverse", "solve_linear_congruence", "diophantine", "coprime_pair"]
