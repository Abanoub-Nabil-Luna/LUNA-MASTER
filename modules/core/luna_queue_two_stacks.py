"""luna_queue_two_stacks — طابور بكومتين.

طابور من كومتين بكلفة ممهّدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class QueueTwoStacks:
        "طابور FIFO بكومتين."

        def __init__(self):
                self._inbox = []
                self._outbox = []

        def enqueue(self, value):
                "يضيف للطابور."
                self._inbox.append(value)

        def dequeue(self):
                "يزيل ويعيد أقدم عنصر."
                if not self._outbox:
                        while self._inbox:
                                self._outbox.append(self._inbox.pop())
                if not self._outbox:
                        raise IndexError("dequeue from empty queue")
                return self._outbox.pop()

        def peek(self):
                "يعيد أقدم عنصر بلا إزالة."
                if not self._outbox:
                        while self._inbox:
                                self._outbox.append(self._inbox.pop())
                if not self._outbox:
                        raise IndexError("peek from empty queue")
                return self._outbox[-1]

        def __len__(self):
                return len(self._inbox) + len(self._outbox)


class StackTwoQueues:
        "كومة LIFO بطابورين مبسّطين."

        def __init__(self):
                self._main = []
                self._aux = []

        def push(self, value):
                self._aux.append(value)
                while self._main:
                        self._aux.append(self._main.pop(0))
                self._main, self._aux = self._aux, self._main

        def pop(self):
                if not self._main:
                        raise IndexError("pop from empty stack")
                return self._main.pop(0)

        def __len__(self):
                return len(self._main)


def queue_trace(operations):
        "يشغّل أوامر نصية على الطابور."
        queue = QueueTwoStacks()
        outputs = []
        for op in operations:
                if op.startswith("enqueue:"):
                        queue.enqueue(int(op.split(":", 1)[1]))
                elif op == "dequeue":
                        outputs.append(queue.dequeue())
                elif op == "peek":
                        outputs.append(queue.peek())
                else:
                        raise ValueError("unknown op")
        return outputs


def valid_queue_order(enqueued, dequeued):
        "هل تسلسل الإخراج ممكن من طابور FIFO؟"
        from collections import deque as dq
        queue = dq(enqueued)
        for expected in dequeued:
                if not queue or queue.popleft() != expected:
                        return False
        return True


__all__ = [
        "QueueTwoStacks", "StackTwoQueues",
        "queue_trace", "valid_queue_order",
]
