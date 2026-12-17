"""luna_cycle_start — بداية الدورة.

فلويد لإيجاد نقطة الالتحام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Node:
        "عقدة قائمة قد تكون حلقيّة."

        def __init__(self, value, next_node=None):
                self.value = value
                self.next = next_node


def has_cycle(head):
        "هل في القائمة دورة؟"
        slow = fast = head
        while fast and fast.next:
                slow = slow.next
                fast = fast.next.next
                if slow is fast:
                        return True
        return False


def cycle_start(head):
        "عقدة بداية الدورة أو None."
        slow = fast = head
        while fast and fast.next:
                slow = slow.next
                fast = fast.next.next
                if slow is fast:
                        slow = head
                        while slow is not fast:
                                slow = slow.next
                                fast = fast.next
                        return slow
        return None


def cycle_length(head):
        "طول الدورة أو 0."
        start = cycle_start(head)
        if not start:
                return 0
        node = start.next
        count = 1
        while node is not start:
                node = node.next
                count += 1
        return count


def break_cycle(head):
        "يقطع الدورة إن وُجدت ويعيد الرأس."
        start = cycle_start(head)
        if not start:
                return head
        node = start
        while node.next is not start:
                node = node.next
        node.next = None
        return head


def make_cyclic(values, link_back):
        "يبني قائمة حلقيّة: آخر عقدة تعود لعنصر فهرس link_back."
        values = list(values)
        nodes = [Node(v) for v in values]
        for i in range(len(nodes) - 1):
                nodes[i].next = nodes[i + 1]
        if nodes and 0 <= int(link_back) < len(nodes):
                nodes[-1].next = nodes[int(link_back)]
        return nodes[0] if nodes else None


__all__ = [
        "Node", "has_cycle", "cycle_start", "cycle_length",
        "break_cycle", "make_cyclic",
]
