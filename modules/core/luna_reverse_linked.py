"""luna_reverse_linked — عكس قائمة مترابطة.

عكس كامل وجزئي وقوائم مجموعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class ListNode:
        "عقدة قائمة مترابطة بسيطة."

        def __init__(self, value, next_node=None):
                self.value = value
                self.next = next_node


def build_list(values):
        "يبني قائمة من قيم."
        head = None
        for value in reversed(list(values)):
                head = ListNode(value, head)
        return head


def to_pylist(head):
        "يحوّل القائمة المترابطة إلى قائمة بايثون."
        out = []
        node = head
        while node:
                out.append(node.value)
                node = node.next
        return out


def reverse_list(head):
        "يعكس القائمة كاملة."
        previous = None
        node = head
        while node:
                next_node = node.next
                node.next = previous
                previous = node
                node = next_node
        return previous


def reverse_between(head, left, right):
        "يعكس مجالًا بالفهارس (من 1)."
        if not head:
                return None
        left = int(left)
        right = int(right)
        if left < 1 or right < left:
                raise ValueError("bad range")
        dummy = ListNode(None, head)
        before = dummy
        for _ in range(left - 1):
                if not before.next:
                        raise ValueError("range out of bounds")
                before = before.next
        start = before.next
        node = start
        previous = None
        for _ in range(right - left + 1):
                next_node = node.next
                node.next = previous
                previous = node
                node = next_node
        before.next = previous
        start.next = node
        return dummy.next


def reverse_k_groups(head, k):
        "يعكس مجموعات من k عقد."
        k = int(k)
        if k <= 0:
                raise ValueError("k must be positive")
        node = head
        count = 0
        while node and count < k:
                node = node.next
                count += 1
        if count < k:
                return head
        previous = None
        node = head
        for _ in range(k):
                next_node = node.next
                node.next = previous
                previous = node
                node = next_node
        head.next = reverse_k_groups(node, k)
        return previous


def find_middle(head):
        "العقدة الوسطى (الأولى من الاثنين)."
        slow = fast = head
        while fast and fast.next and fast.next.next:
                slow = slow.next
                fast = fast.next.next
        return slow


__all__ = [
        "ListNode", "build_list", "to_pylist", "reverse_list",
        "reverse_between", "reverse_k_groups", "find_middle",
]
