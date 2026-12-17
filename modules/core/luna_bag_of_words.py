"""luna_bag_of_words — حقيبة كلمات تمثيلية.

متجهات عدّ بسيطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def tokenize(text):
        "كلمات صغيرة."
        tokens = []
        current = []
        for char in str(text):
                if char.isalnum():
                        current.append(char.lower())
                elif current:
                        tokens.append("".join(current))
                        current = []
        if current:
                tokens.append("".join(current))
        return tokens


def bag_of_words(text):
        "قاموس عدّ الكلمات."
        bag = {}
        for token in tokenize(text):
                bag[token] = bag.get(token, 0) + 1
        return bag


def vocabulary(texts):
        "المفردات المرتبة لمجموعة نصوص."
        vocab = set()
        for text in texts:
                vocab.update(bag_of_words(text).keys())
        return sorted(vocab)


def vectorize(text, vocab):
        "متجه عدّ حسب مفردات."
        bag = bag_of_words(text)
        return [bag.get(word, 0) for word in vocab]


def vectorize_all(texts):
        "مصفوفة نصوص × مفردات."
        vocab = vocabulary(texts)
        return vocab, [vectorize(text, vocab) for text in texts]


def cosine_from_bags(bag_a, bag_b):
        "تشابه جيبية من قاموسين."
        common = set(bag_a) & set(bag_b)
        dot = sum(bag_a[w] * bag_b[w] for w in common)
        norm_a = sum(v * v for v in bag_a.values()) ** 0.5
        norm_b = sum(v * v for v in bag_b.values()) ** 0.5
        if norm_a == 0 or norm_b == 0:
                return 0.0
        return round(dot / (norm_a * norm_b), 6)


def text_similarity(a, b):
        "تشابه نصين مباشر."
        return cosine_from_bags(bag_of_words(a), bag_of_words(b))


__all__ = [
        "tokenize", "bag_of_words", "vocabulary", "vectorize",
        "vectorize_all", "cosine_from_bags", "text_similarity",
]
