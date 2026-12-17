"""luna_haversine — مسافات جغرافية الكبرى بين إحداثيات خط الطول/العرض.

هافرساين، إينمان التقريبي، اتجاه بوصلة، وهدف إزاحة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math

EARTH_RADIUS_KM = 6371.0088


def _to_radians(degrees):
    return degrees * _math.pi / 180.0


def _validate(lat, lon):
    if not -90 <= lat <= 90:
        raise ValueError("latitude out of range: " + str(lat))
    if not -180 <= lon <= 180:
        raise ValueError("longitude out of range: " + str(lon))


def haversine_km(lat1, lon1, lat2, lon2, radius_km=EARTH_RADIUS_KM):
    "المسافة الكبرى بالكيلومترات."
    _validate(lat1, lon1)
    _validate(lat2, lon2)
    phi1 = _to_radians(lat1)
    phi2 = _to_radians(lat2)
    dphi = _to_radians(lat2 - lat1)
    dlmb = _to_radians(lon2 - lon1)
    a = _math.sin(dphi / 2) ** 2 + _math.cos(phi1) * _math.cos(phi2) * _math.sin(dlmb / 2) ** 2
    c = 2 * _math.atan2(_math.sqrt(a), _math.sqrt(1 - a))
    return radius_km * c


def haversine_m(lat1, lon1, lat2, lon2):
    "المسافة بالمتر."
    return haversine_km(lat1, lon1, lat2, lon2) * 1000.0


def equirectangular_km(lat1, lon1, lat2, lon2):
    "تقريب إينمان-مستطيلي (سريع للمسافات القصيرة)."
    _validate(lat1, lon1)
    _validate(lat2, lon2)
    x = _to_radians(lon2 - lon1) * _math.cos(_to_radians((lat1 + lat2) / 2.0))
    y = _to_radians(lat2 - lat1)
    return EARTH_RADIUS_KM * _math.hypot(x, y)


def bearing_deg(lat1, lon1, lat2, lon2):
    "اتجاه البوصلة الأولي بالدرجات 0..360 (شمال=0)."
    _validate(lat1, lon1)
    _validate(lat2, lon2)
    phi1 = _to_radians(lat1)
    phi2 = _to_radians(lat2)
    dlmb = _to_radians(lon2 - lon1)
    y = _math.sin(dlmb) * _math.cos(phi2)
    x = _math.cos(phi1) * _math.sin(phi2) - _math.sin(phi1) * _math.cos(phi2) * _math.cos(dlmb)
    angle = _math.degrees(_math.atan2(y, x))
    return (angle + 360.0) % 360.0


def compass_label(bearing):
    "اسم الاتجاه بالعربية من 16 قطاعًا."
    sectors = ["ش", "ش ش ق", "ش ق", "ق ش ق", "ق", "ق ج ق", "ج ق", "ج ج ق",
               "ج", "ج ج غ", "ج غ", "غ ج غ", "غ", "غ ش غ", "ش غ", "ش ش غ"]
    idx = int(((bearing % 360) + 11.25) // 22.5) % 16
    return sectors[idx]


def destination_point(lat, lon, bearing_degrees, distance_km):
    "النقطة الهدف بعد التحرك مسافة باتجاه معين."
    _validate(lat, lon)
    delta = distance_km / EARTH_RADIUS_KM
    theta = _to_radians(bearing_degrees)
    phi1 = _to_radians(lat)
    lmb1 = _to_radians(lon)
    phi2 = _math.asin(_math.sin(phi1) * _math.cos(delta) + _math.cos(phi1) * _math.sin(delta) * _math.cos(theta))
    lmb2 = lmb1 + _math.atan2(_math.sin(theta) * _math.sin(delta) * _math.cos(phi1),
                              _math.cos(delta) - _math.sin(phi1) * _math.sin(phi2))
    lon_out = (_math.degrees(lmb2) + 540.0) % 360.0 - 180.0
    return (_math.degrees(phi2), lon_out)


def total_path_km(points, close=False):
    "طول مسار من نقاط (خط عرض، خط طول)."
    if len(points) < 2:
        raise ValueError("need at least 2 points")
    total = 0.0
    seq = list(points) + ([points[0]] if close else [])
    for i in range(len(seq) - 1):
        total += haversine_km(seq[i][0], seq[i][1], seq[i + 1][0], seq[i + 1][1])
    return total


__all__ = [
    "EARTH_RADIUS_KM", "haversine_km", "haversine_m", "equirectangular_km",
    "bearing_deg", "compass_label", "destination_point", "total_path_km",
]
