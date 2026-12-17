"""luna_trie — شجرة بادئات (Trie) للكلمات العربية والإنجليزية.

إضافة، بحث، بادئات، حذف، وتعداد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class TrieNode:
    "عقدة شجرة بادئات."

    __slots__ = ("children", "is_word", "count")

    def __init__(self):
        self.children = {}
        self.is_word = False
        self.count = 0


class Trie:
    "شجرة بادئات بمفاتيح نصية."

    def __init__(self):
        self.root = TrieNode()
        self._size = 0

    def add(self, word):
        "يضيف كلمة ويرجع True إذا كانت جديدة."
        word = str(word or "")
        if not word:
            raise ValueError("word cannot be empty")
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
            node.count += 1
        if node.is_word:
            return False
        node.is_word = True
        self._size += 1
        return True

    def contains(self, word):
        "هل الكلمة موجودة ككلمة كاملة؟"
        node = self._walk(str(word or ""))
        return node is not None and node.is_word

    def _walk(self, text):
        node = self.root
        for ch in text:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    def has_prefix(self, prefix):
        "هل توجد أي كلمة بهذه البادئة؟"
        node = self._walk(str(prefix or ""))
        return node is not None

    def remove(self, word):
        "يحذف كلمة؛ يرجع True لو حُذفت."
        word = str(word or "")
        if not self.contains(word):
            return False
        node = self.root
        chain = [node]
        for ch in word:
            node = node.children[ch]
            node.count -= 1
            chain.append(node)
        chain[-1].is_word = False
        self._size -= 1
        for i in range(len(word) - 1, -1, -1):
            parent = chain[i]
            ch = word[i]
            if chain[i + 1].count <= 0:
                del parent.children[ch]
            else:
                break
        return True

    def words_with_prefix(self, prefix, limit=None):
        "كل الكلمات التي تبدأ بالبادئة."
        node = self._walk(str(prefix or ""))
        if node is None:
            return []
        out = []
        stack = [(node, str(prefix or ""))]
        while stack and (limit is None or len(out) < limit):
            current, text = stack.pop()
            if current.is_word:
                out.append(text)
            for ch in sorted(current.children.keys(), reverse=True):
                stack.append((current.children[ch], text + ch))
        return out

    def longest_common_prefix(self):
        "أطول بادئة مشتركة لكل الكلمات."
        if self._size == 0:
            return ""
        prefix = ""
        node = self.root
        while len(node.children) == 1 and not node.is_word:
            ch = next(iter(node.children))
            prefix += ch
            node = node.children[ch]
        return prefix

    def autocomplete(self, prefix, limit=5):
        "اقتراحات أكمل."
        return self.words_with_prefix(prefix, limit=limit)

    def __len__(self):
        return self._size

    def all_words(self):
        "كل الكلمات مرتبة."
        return self.words_with_prefix("")

    def count_prefix(self, prefix):
        "عدد الكلمات بالبادئة."
        node = self._walk(str(prefix or ""))
        if node is None:
            return 0
        return sum(1 for w in self.words_with_prefix(prefix))


def build_trie(words):
    "يبني شجرة من قائمة كلمات."
    trie = Trie()
    for w in words:
        trie.add(w)
    return trie


__all__ = [
    "Trie", "TrieNode", "build_trie",
]
