"""luna_trie_prefix — شجرة بادئات (Trie).

إضافة وبحث وأدوات. مكتبة قياسية فقط.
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
        "شجرة بادئات لكلمات."

        def __init__(self):
                self.root = TrieNode()
                self.word_count = 0

        def insert(self, word):
                "يضيف كلمة."
                word = str(word)
                if not word:
                        raise ValueError("empty word")
                node = self.root
                for char in word:
                        node = node.children.setdefault(char, TrieNode())
                        node.count += 1
                if not node.is_word:
                        node.is_word = True
                        self.word_count += 1

        def contains(self, word):
                "هل الكلمة موجودة؟"
                node = self._walk(str(word))
                return node is not None and node.is_word

        def starts_with(self, prefix):
                "هل توجد كلمات بالبادئة؟"
                return self._walk(str(prefix)) is not None

        def count_prefix(self, prefix):
                "عدد الكلمات التي مرت بالبادئة (تقريبي بإدراجات)."
                node = self._walk(str(prefix))
                return node.count if node else 0

        def words_with_prefix(self, prefix, limit=20):
                "كلمات تبدأ ببادئة."
                node = self._walk(str(prefix))
                if node is None:
                        return []
                out = []

                def collect(current, path):
                        if len(out) >= int(limit):
                                return
                        if current.is_word:
                                out.append(path)
                        for char in sorted(current.children):
                                collect(current.children[char], path + char)

                collect(node, str(prefix))
                return out

        def delete(self, word):
                "يحذف كلمة أو يرفع خطأ."
                word = str(word)
                if not self.contains(word):
                        raise KeyError(word)
                node = self.root
                stack = []
                for char in word:
                        node = node.children[char]
                        node.count -= 1
                        stack.append((node, char))
                node.is_word = False
                self.word_count -= 1
                current = self.root
                for index, char in enumerate(word):
                        child = current.children[char]
                        if child.count == 0 and not child.is_word:
                                del current.children[char]
                                return
                        current = child

        def _walk(self, text):
                "يمشي على مسار نصي."
                node = self.root
                for char in text:
                        if char not in node.children:
                                return None
                        node = node.children[char]
                return node


def longest_common_prefix(words):
        "أطول بادئة مشتركة عبر شجرة."
        if not words:
                return ""
        trie = Trie()
        for word in words:
                trie.insert(word)
        prefix = ""
        node = trie.root
        while len(node.children) == 1 and not node.is_word:
                char = next(iter(node.children))
                prefix += char
                node = node.children[char]
        return prefix


__all__ = ["Trie", "TrieNode", "longest_common_prefix"]
