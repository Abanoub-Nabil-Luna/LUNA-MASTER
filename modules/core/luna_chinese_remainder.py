"""luna_chinese_remainder — نظرية الباقي الصيني.

حل أنظمة التوافقات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _mod_inverse(a, m):
        "معكوس نمطي داخلي."
        g, x = _extended(a % m, m)
        if g != 1:
                raise ValueError("moduli must be pairwise coprime")
        return x % m


def _extended(a, b):
        "خوارزمية بِزو المختصرة."
        old_r, r = a, b
        old_s, s = 1, 0
        while r != 0:
                quotient = old_r // r
                old_r, r = r, old_r - quotient * r
                old_s, s = s, old_s - quotient * s
        return old_r, old_s


def chinese_remainder(remainders, moduli):
        "يحل نظام x ≡ r_i (mod m_i)."
        remainders = [int(r) for r in remainders]
        moduli = [int(m) for m in moduli]
        if not remainders or len(remainders) != len(moduli):
                raise ValueError("equal non-empty lists required")
        if any(m <= 0 for m in moduli):
                raise ValueError("moduli must be positive")
        total = 1
        for modulus in moduli:
                total *= modulus
        result = 0
        for remainder, modulus in zip(remainders, moduli):
                partial = total // modulus
                result += remainder * partial * _mod_inverse(partial, modulus)
        return result % total


def verify_solution(value, remainders, moduli):
        "يتحقق من حل النظام."
        for remainder, modulus in zip(remainders, moduli):
                if value % modulus != remainder % modulus:
                        return False
        return True


def crt_product(moduli):
        "جداء المعاملات."
        moduli = [int(m) for m in moduli]
        if not moduli:
                raise ValueError("no moduli")
        product = 1
        for modulus in moduli:
                product *= modulus
        return product


def smallest_solution(remainders, moduli):
        "أصغر حل غير سالب."
        return chinese_remainder(remainders, moduli)


__all__ = ["chinese_remainder", "verify_solution", "crt_product", "smallest_solution"]
