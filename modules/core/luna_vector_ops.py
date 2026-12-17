"""luna_vector_ops — عمليات متجهات: جمع، ضرب نقطي، أطوال، مسافات، زوايا.

على قوائم أرقام بطول متساوٍ. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def _check_pair(a, b):
    if len(a) != len(b):
        raise ValueError("length mismatch")
    if not a:
        raise ValueError("empty vectors")


def add(a, b):
    "جمع متجهين."
    _check_pair(a, b)
    return [x + y for x, y in zip(a, b)]


def sub(a, b):
    "طرح متجهين."
    _check_pair(a, b)
    return [x - y for x, y in zip(a, b)]


def scale(v, factor):
    "ضرب قياسي."
    if not v:
        raise ValueError("empty vector")
    return [x * factor for x in v]


def dot(a, b):
    "الضرب النقطي."
    _check_pair(a, b)
    return sum(x * y for x, y in zip(a, b))


def norm(v):
    "الطول الإقليدي."
    if not v:
        raise ValueError("empty vector")
    return _math.sqrt(sum(x * x for x in v))


def normalize(v):
    "متجه وحدة؛ الصفري يبقى صفريًا."
    length = norm(v)
    if length == 0:
        return [0.0 for _ in v]
    return [x / length for x in v]


def distance(a, b):
    "المسافة الإقليدية."
    _check_pair(a, b)
    return _math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def manhattan(a, b):
    "مسافة مانهاتن."
    _check_pair(a, b)
    return sum(abs(x - y) for x, y in zip(a, b))


def chebyshev(a, b):
    "مسافة تشيبيشيف (أكبر فرق بُعد)."
    _check_pair(a, b)
    return max(abs(x - y) for x, y in zip(a, b))


def angle_between(a, b, degrees=False):
    "الزاوية بين متجهين بالراديان (أو درجات)."
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:
        raise ValueError("zero vector has no angle")
    cosine = dot(a, b) / (na * nb)
    cosine = max(-1.0, min(1.0, cosine))
    angle = _math.acos(cosine)
    return _math.degrees(angle) if degrees else angle


def cross2d(a, b):
    "الضرب الاتجاهي لمتجهين ثنائيي الأبعاد (عدد)."
    if len(a) != 2 or len(b) != 2:
        raise ValueError("cross2d needs 2d vectors")
    return a[0] * b[1] - a[1] * b[0]


def projection(a, b):
    "إسقاط a على b."
    nb2 = dot(b, b)
    if nb2 == 0:
        raise ValueError("cannot project onto zero vector")
    factor = dot(a, b) / nb2
    return [factor * x for x in b]


def lerp(a, b, t):
    "الاستيفاء الخطي بين متجهين عند t."
    _check_pair(a, b)
    if not 0 <= t <= 1:
        raise ValueError("t must be in [0,1]")
    return [(1 - t) * x + t * y for x, y in zip(a, b)]


def elementwise_mul(a, b):
    "ضرب عنصر بعنصر (هادامار)."
    _check_pair(a, b)
    return [x * y for x, y in zip(a, b)]


def is_parallel(a, b, epsilon=1e-9):
    "هل متجهان متوازيان؟"
    if len(a) != 2 or len(b) != 2:
        raise ValueError("parallel test supports 2d only")
    return abs(cross2d(a, b)) < epsilon


__all__ = [
    "add", "sub", "scale", "dot", "norm", "normalize", "distance",
    "manhattan", "chebyshev", "angle_between", "cross2d", "projection",
    "lerp", "elementwise_mul", "is_parallel",
]
