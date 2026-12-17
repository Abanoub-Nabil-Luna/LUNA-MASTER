"""luna_queue_via_stacks — طابور بمكدسين.

محاكاة طابور بمكدسين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class QueueViaStacks:
        "طابور FIFO باستخدام مكدسين."

        def __init__(self):
                self.inbox = []
                self.outbox = []

        def enqueue(self, value):
                "يُدخل عنصرًا."
                self.inbox.append(value)

        def dequeue(self):
                "يُخرج أول عنصر."
                if not self.outbox:
                        while self.inbox:
                                self.outbox.append(self.inbox.pop())
                if not self.outbox:
                        raise IndexError("empty queue")
                return self.outbox.pop()

        def peek(self):
                "أول عنصر دون إخراج."
                if not self.outbox:
                        while self.inbox:
                                self.outbox.append(self.inbox.pop())
                if not self.outbox:
                        return None
                return self.outbox[-1]

        def __len__(self):
                return len(self.inbox) + len(self.outbox)


class StackViaQueues:
        "مكدس LIFO باستخدام طابور واحد."

        def __init__(self):
                self.items = []

        def push(self, value):
                "يدفع عنصرًا."
                self.items.append(value)
                for _ in range(len(self.items) - 1):
                        self.items.append(self.items.pop(0))

        def pop(self):
                "يسحب القمة."
                if not self.items:
                        raise IndexError("empty stack")
                return self.items.pop(0)

        def top(self):
                "القمة دون سحب."
                if not self.items:
                        return None
                return self.items[0]

        def __len__(self):
                return len(self.items)


def queue_order_check(operations):
        "يطبق عمليات (in, x) / (out,) ويعيد المخرجات."
        queue = QueueViaStacks()
        out = []
        for op in operations:
                if op[0] == "in":
                        queue.enqueue(op[1])
                elif op[0] == "out":
                        out.append(queue.dequeue())
                else:
                        raise ValueError("unknown op")
        return out


__all__ = [
        "QueueViaStacks", "StackViaQueues", "queue_order_check",
]
