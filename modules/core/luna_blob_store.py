"""luna_blob_store — مخزن كائنات مفهرس بالبصمة (content-addressed).

تكرار تلقائي بالتجزئة sha256، وقوائم وقراءة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import hashlib as _hashlib
import binascii as _binascii


class BlobStore:
    "مخزن ثنائي في الذاكرة: put يرجع البصمة، get يقرأ بها."

    def __init__(self):
        self._blobs = {}
        self._order = []

    def put(self, data):
        "يخزن محتوى ويرجع بصمته؛ التكرار لا يضاعف التخزين."
        if isinstance(data, str):
            data = data.encode("utf-8")
        if not isinstance(data, bytes):
            raise ValueError("blob must be bytes or str")
        digest = _hashlib.sha256(data).hexdigest()
        if digest not in self._blobs:
            self._blobs[digest] = bytes(data)
            self._order.append(digest)
        return digest

    def get(self, digest, default=None):
        "يرجع المحتوى بالبصمة أو افتراضيًا None."
        if not isinstance(digest, str) or len(digest) != 64:
            raise ValueError("digest must be a sha256 hex string")
        try:
            _binascii.unhexlify(digest)
        except _binascii.Error:
            raise ValueError("digest is not valid hex")
        return self._blobs.get(digest.lower(), default)

    def has(self, digest):
        "هل البصمة موجودة؟"
        return str(digest).lower() in self._blobs

    def delete(self, digest):
        "يحذف بصمة؛ يرجع True إن حُذفت."
        digest = str(digest).lower()
        if digest in self._blobs:
            del self._blobs[digest]
            self._order.remove(digest)
            return True
        return False

    def size(self, digest):
        "حجم الكائن بالبايت."
        blob = self.get(digest)
        return len(blob) if blob is not None else 0

    def digest_of(self, data):
        "بصمة محتوى دون تخزينه."
        if isinstance(data, str):
            data = data.encode("utf-8")
        return _hashlib.sha256(data).hexdigest()

    def list_all(self):
        "بصمات بترتيب الإدخال."
        return list(self._order)

    def total_bytes(self):
        "مجموع البايتات المخزنة."
        return sum(len(b) for b in self._blobs.values())

    def count(self):
        "عدد الكائنات."
        return len(self._blobs)

    def clear(self):
        "يفرغ المخزن."
        self._blobs.clear()
        self._order.clear()


def dedupe_list(items):
    "يرجع البصمات الفريدة لمحتوى قائمة."
    store = BlobStore()
    return [store.put(item) for item in items]


def unique_contents(items):
    "المحتويات الفريدة بترتيب أول ظهور."
    seen = set()
    out = []
    for item in items:
        key = item if isinstance(item, bytes) else str(item).encode("utf-8")
        digest = _hashlib.sha256(key).hexdigest()
        if digest not in seen:
            seen.add(digest)
            out.append(item)
    return out


def verify(data, digest):
    "هل بصمة المحتوى مطابقة؟"
    if isinstance(data, str):
        data = data.encode("utf-8")
    return _hashlib.sha256(data).hexdigest() == str(digest).lower()


def short_digest(digest, length=8):
    "اختصار بصمة للعرض."
    digest = str(digest)
    if len(digest) < length:
        raise ValueError("digest too short to shorten")
    return digest[:length]


__all__ = [
    "BlobStore", "dedupe_list", "unique_contents", "verify", "short_digest",
]
