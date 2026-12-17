"""luna_trie_lite — شجرة بادئات مبسطة.

إضافة وبحث وأذواق بادئات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Trie:
    "شجرة بادئات لكلمات."

    def __init__(self):
        self._root = {}

    def _node(self, word, create=True):
        "عقدة نهاية كلمة."
        node = self._root
        for ch in str(word):
            if ch not in node:
                if not create:
                    return None
                node[ch] = {}
            node = node[ch]
        return node

    def insert(self, word):
        "يضيف كلمة."
        word = str(word)
        if not word:
            raise ValueError("empty word")
        node = self._node(word)
        node["$"] = True

    def contains(self, word):
        "هل الكلمة موجودة كاملة؟"
        node = self._node(word, create=False)
        return bool(node) and node.get("$") is True

    def starts_with(self, prefix):
        "هل توجد كلمات بهذه البادئة؟"
        return self._node(prefix, create=False) is not None

    def delete(self, word):
        "يحذف كلمة إن كانت موجودة."
        word = str(word)
        if not self.contains(word):
            return False
        stack = [(self._root, None, None)]
        path = []
        node = self._root
        for ch in word:
            path.append((node, ch))
            node = node[ch]
        node.pop("$", None)
        for parent, ch in reversed(path):
            child = parent[ch]
            if not child:
                del parent[ch]
            else:
                break
        return True

    def words_with_prefix(self, prefix, limit=None):
        "كل الكلمات ببادئة."
        node = self._node(prefix, create=False)
        if node is None:
            return []
        out = []
        stack = [(node, str(prefix))]
        while stack and (limit is None or len(out) < int(limit)):
            current, word = stack.pop()
            if current.get("$") is True:
                out.append(word)
            for ch in sorted(current, reverse=True):
                if ch != "$":
                    stack.append((current[ch], word + ch))
        return out

    def all_words(self):
        "كل الكلمات مرتبة."
        return sorted(self.words_with_prefix(""))

    def count(self):
        "عدد الكلمات."
        return len(self.all_words())

    def longest_common_prefix(self):
        "أطول بادئة مشتركة لكل الكلمات."
        words = self.all_words()
        if not words:
            return ""
        first = words[0]
        prefix = ""
        for index, ch in enumerate(first):
            if all(w.startswith(prefix + ch) for w in words):
                prefix += ch
            else:
                break
        return prefix


def autocomplete(trie, prefix, limit=5):
    "اقتراحات سريعة."
    return trie.words_with_prefix(str(prefix), limit=limit)


def build_trie(words):
    "يبني شجرة من قائمة."
    trie = Trie()
    for word in words:
        trie.insert(word)
    return trie


def prefix_groups(words):
    "يجمع الكلمات ببادئتها الشائعة الأولى."
    trie = build_trie(words)
    groups = {}
    for word in words:
        node = trie._node(word, create=False)
        groups[word] = word
    return groups


__all__ = [
    "Trie", "autocomplete", "build_trie", "prefix_groups",
]
