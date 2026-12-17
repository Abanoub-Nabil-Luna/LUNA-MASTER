"""luna_bitset — مصفوفة بت مرنة بعمليات منطقية وإحصاء.

ضبط، مسح، قلب، وعمليات AND/OR/XOR. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Bitset:
    "مصفوفة بت بطول ثابت."

    def __init__(self, size, bits=None):
        size = int(size)
        if size <= 0:
            raise ValueError("size must be positive")
        self.size = size
        if bits is None:
            self._words = [0] * ((size + 63) // 64)
        else:
            self._words = list(bits)
            self._words += [0] * (((size + 63) // 64) - len(self._words))

    @staticmethod
    def from_string(text):
        "يبني من سلسلة 0/1."
        data = str(text or "")
        if data and not set(data) <= {"0", "1"}:
            raise ValueError("only 0/1 allowed")
        bs = Bitset(max(len(data), 1))
        for i, ch in enumerate(data):
            if ch == "1":
                bs.set(i)
        return bs

    @staticmethod
    def from_int(value, size):
        "يبني من عدد صحيح."
        if value < 0:
            raise ValueError("value must be non-negative")
        if value >= (1 << size):
            raise ValueError("value does not fit in size")
        bs = Bitset(size)
        bs._words[0] = value
        return bs

    def set(self, index, value=True):
        "يضبط بتًا."
        index = int(index)
        if not 0 <= index < self.size:
            raise ValueError("index out of range: " + str(index))
        word, bit = index // 64, index % 64
        if value:
            self._words[word] |= 1 << bit
        else:
            self._words[word] &= ~(1 << bit)

    def clear(self, index):
        "يمسح بتًا."
        self.set(index, False)

    def get(self, index):
        "يقرأ بتًا."
        index = int(index)
        if not 0 <= index < self.size:
            raise ValueError("index out of range: " + str(index))
        word, bit = index // 64, index % 64
        return bool(self._words[word] & (1 << bit))

    def flip(self, index=None):
        "يقلب بتًا أو الكل."
        if index is None:
            for i in range(self.size):
                self.flip(i)
            return
        self.set(index, not self.get(index))

    def count(self):
        "عدد البتات المضبوطة."
        total = 0
        for w in self._words:
            x = w
            while x:
                x &= x - 1
                total += 1
        return total

    def any(self):
        "هل يوجد بت مضبوط؟"
        return any(self._words)

    def none(self):
        "هل كل البتات صفر؟"
        return not self.any()

    def to_string(self):
        "تمثيل 0/1."
        return "".join("1" if self.get(i) else "0" for i in range(self.size))

    def to_int(self):
        "كعدد صحيح."
        return self._words[0] if self._words else 0

    def to_indices(self):
        "فهارس البتات المضبوطة."
        return [i for i in range(self.size) if self.get(i)]

    def _require_same_size(self, other):
        if not isinstance(other, Bitset) or other.size != self.size:
            raise ValueError("bitset size mismatch")

    def and_(self, other):
        "تقاطع منطقي (يعيد جديدة)."
        self._require_same_size(other)
        out = Bitset(self.size)
        out._words = [a & b for a, b in zip(self._words, other._words)]
        return out

    def or_(self, other):
        "اتحاد منطقي."
        self._require_same_size(other)
        out = Bitset(self.size)
        out._words = [a | b for a, b in zip(self._words, other._words)]
        return out

    def xor_(self, other):
        "فرق متناظر."
        self._require_same_size(other)
        out = Bitset(self.size)
        out._words = [a ^ b for a, b in zip(self._words, other._words)]
        return out

    def not_(self):
        "المتممة داخل الحجم."
        out = Bitset(self.size)
        for i in range(self.size):
            if not self.get(i):
                out.set(i)
        return out

    def __eq__(self, other):
        return isinstance(other, Bitset) and self.size == other.size and self._words == other._words

    def __repr__(self):
        return "Bitset(" + self.to_string() + ")"


def popcount(value):
    "عدد البتات المضبوطة في عدد صحيح."
    if value < 0:
        raise ValueError("value must be non-negative")
    count = 0
    while value:
        value &= value - 1
        count += 1
    return count


def bit_masks(flags):
    "يحول أسماء أعلام إلى قناع رقمي."
    mask = 0
    for i, name in enumerate(flags):
        mask |= 1 << i
    return mask


__all__ = [
    "Bitset", "popcount", "bit_masks",
]
