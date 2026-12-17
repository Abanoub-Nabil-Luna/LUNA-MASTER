"""luna_monotonic_stack — الكومة الرتيبة.

أنماط كومة رتيبة شائعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def remove_adjacent_duplicates(text):
        "يزيل الأزواج المتجاورة المتكررة."
        stack = []
        for ch in str(text):
                if stack and stack[-1] == ch:
                        stack.pop()
                else:
                        stack.append(ch)
        return "".join(stack)


def remove_k_digits(number, k):
        "يزيل k رقمًا لأصغر ناتج."
        number = str(number)
        k = int(k)
        if k < 0 or k > len(number):
                raise ValueError("bad k")
        stack = []
        for digit in number:
                while k and stack and stack[-1] > digit:
                        stack.pop()
                        k -= 1
                stack.append(digit)
        while k:
                stack.pop()
                k -= 1
        result = "".join(stack).lstrip("0")
        return result or "0"


def asteroid_collision(asteroids):
        "يحاكي اصطدام الكويكبات (+ يمين، - يسار)."
        stack = []
        for value in asteroids:
                value = int(value)
                alive = True
                while alive and value < 0 and stack and stack[-1] > 0:
                        if stack[-1] < -value:
                                stack.pop()
                                continue
                        if stack[-1] == -value:
                                stack.pop()
                        alive = False
                if alive:
                        stack.append(value)
        return stack


def sum_subarray_mins(values):
        "مجموع أدنى كل متتابعة (تعقيد O(n) بكومة رتيبة)."
        values = list(values)
        n = len(values)
        stack = []
        prev = [0] * n
        for i in range(n):
                while stack and values[stack[-1]] >= values[i]:
                        stack.pop()
                prev[i] = stack[-1] if stack else -1
                stack.append(i)
        stack = []
        nxt = [0] * n
        for i in range(n - 1, -1, -1):
                while stack and values[stack[-1]] > values[i]:
                        stack.pop()
                nxt[i] = stack[-1] if stack else n
                stack.append(i)
        return sum(values[i] * (i - prev[i]) * (nxt[i] - i) for i in range(n))


def validate_stack_sequence(pushed, popped):
        "هل تسلسل السحب ممكن؟"
        stack = []
        pop_index = 0
        for value in pushed:
                stack.append(value)
                while stack and pop_index < len(popped) and stack[-1] == popped[pop_index]:
                        stack.pop()
                        pop_index += 1
        return pop_index == len(popped)


__all__ = [
        "remove_adjacent_duplicates", "remove_k_digits", "asteroid_collision",
        "sum_subarray_mins", "validate_stack_sequence",
]
