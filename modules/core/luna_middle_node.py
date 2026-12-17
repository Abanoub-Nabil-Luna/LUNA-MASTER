"""luna_middle_node — وسط القائمة.

مؤشران سريع وبطيء وقوائم فهرسية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Node:
        "عقدة قائمة مفردة."

        def __init__(self, value, next_node=None):
                self.value = value
                self.next = next_node


def build(values):
        "يبني قائمة من قيم."
        head = None
        for value in reversed(list(values)):
                head = Node(value, head)
        return head


def collect(head):
        "يجمع القيم في قائمة."
        out = []
        while head:
                out.append(head.value)
                head = head.next
        return out


def middle_node(head):
        "العقدة الوسطى (الثانية من الاثنين عند الزوجية)."
        slow = fast = head
        while fast and fast.next:
                slow = slow.next
                fast = fast.next.next
        return slow


def middle_value(head):
        "قيمة العقدة الوسطى أو None."
        node = middle_node(head)
        return node.value if node else None


def nth_from_end(head, n):
        "العقدة رقم n من النهاية (من 1)."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        lead = head
        for _ in range(n):
                if not lead:
                        return None
                lead = lead.next
        trail = head
        while lead:
                lead = lead.next
                trail = trail.next
        return trail


def remove_nth_from_end(head, n):
        "يحذف العقدة رقم n من النهاية ويعيد الرأس."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        dummy = Node(None, head)
        lead = dummy
        for _ in range(n + 1):
                if not lead:
                        return head
                lead = lead.next
        trail = dummy
        while lead:
                lead = lead.next
                trail = trail.next
        trail.next = trail.next.next if trail.next else None
        return dummy.next


def length_of(head):
        "طول القائمة."
        count = 0
        while head:
                count += 1
                head = head.next
        return count


__all__ = [
        "Node", "build", "collect", "middle_node", "middle_value",
        "nth_from_end", "remove_nth_from_end", "length_of",
]
