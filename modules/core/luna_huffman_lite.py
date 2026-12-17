"""luna_huffman_lite — شيفرة هوفمان.

ترميز أطوال متغيرة من تكرارات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import heapq


def char_frequencies(text):
        "قاموس تكرارات الأحرف."
        text = str(text)
        frequencies = {}
        for char in text:
                frequencies[char] = frequencies.get(char, 0) + 1
        return frequencies


def build_huffman_codes(text):
        "قاموس حرف→رمز من نص."
        frequencies = char_frequencies(text)
        if not frequencies:
                return {}
        if len(frequencies) == 1:
                char = next(iter(frequencies))
                return {char: "0"}
        heap = []
        counter = 0
        for char, freq in sorted(frequencies.items()):
                heapq.heappush(heap, (freq, counter, {"leaf": char}))
                counter += 1
        while len(heap) > 1:
            f1, _, node1 = heapq.heappop(heap)
            f2, _, node2 = heapq.heappop(heap)
            heapq.heappush(heap, (f1 + f2, counter, {"left": node1, "right": node2}))
            counter += 1
        codes = {}

        def walk(node, prefix):
                if "leaf" in node:
                        codes[node["leaf"]] = prefix or "0"
                        return
                walk(node["left"], prefix + "0")
                walk(node["right"], prefix + "1")

        walk(heap[0][2], "")
        return codes


def encode_text(text):
        "نص مشفّر مع جدول الرموز."
        codes = build_huffman_codes(text)
        encoded = "".join(codes[char] for char in str(text))
        return encoded, codes


def decode_bits(bits, codes):
        "فكّ سلسلة بتات عبر جدول رموز."
        bits = str(bits)
        reverse = {code: char for char, code in codes.items()}
        out = []
        current = ""
        for bit in bits:
                current += bit
                if current in reverse:
                        out.append(reverse[current])
                        current = ""
        if current:
                raise ValueError("dangling bits")
        return "".join(out)


def compression_ratio_bits(text):
        "نسبة ضغط هوفمان مقابل 8 بت/حرف."
        text = str(text)
        if not text:
                return 0.0
        encoded, _ = encode_text(text)
        original_bits = 8 * len(text)
        return round(len(encoded) / original_bits, 4)


__all__ = [
        "char_frequencies", "build_huffman_codes", "encode_text",
        "decode_bits", "compression_ratio_bits",
]
