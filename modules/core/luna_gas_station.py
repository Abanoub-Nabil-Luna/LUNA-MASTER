"""luna_gas_station — محطة الوقود.

دورة كاملة بوقود وكلفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def can_complete_circuit(gas, cost):
        "فهرس البداية الصالح أو -1."
        gas = [int(g) for g in gas]
        cost = [int(c) for c in cost]
        if len(gas) != len(cost):
                raise ValueError("length mismatch")
        total = sum(gas) - sum(cost)
        if total < 0:
                return -1
        start = 0
        tank = 0
        for index in range(len(gas)):
                tank += gas[index] - cost[index]
                if tank < 0:
                        start = index + 1
                        tank = 0
        return start


def circuit_balance(gas, cost, start):
        "هل يمكن إكمال الدورة من بداية معينة؟"
        gas = [int(g) for g in gas]
        cost = [int(c) for c in cost]
        start = int(start)
        if not (0 <= start < len(gas)):
                raise IndexError("bad start")
        tank = 0
        size = len(gas)
        for offset in range(size):
                index = (start + offset) % size
                tank += gas[index] - cost[index]
                if tank < 0:
                        return False
        return True


def min_refuel_stops(target, start_fuel, stations):
        "أقل عدد تعبئات للوصول للهدف."
        target = int(target)
        start_fuel = int(start_fuel)
        stations = sorted((int(p), int(f)) for p, f in stations)
        if start_fuel >= target:
                return 0
        import heapq
        available = []
        fuel = start_fuel
        stops = 0
        position = 0
        index = 0
        while fuel < target:
                while index < len(stations) and stations[index][0] <= fuel:
                        heapq.heappush(available, -stations[index][1])
                        index += 1
                if not available:
                        return -1
                fuel += -heapq.heappop(available)
                stops += 1
        return stops


def total_cost(gas, cost, start, laps):
        "الكلفة الإجمالية لعدد لفّات من بداية."
        gas = [int(g) for g in gas]
        cost = [int(c) for c in cost]
        start = int(start)
        laps = int(laps)
        if not (0 <= start < len(gas)) or laps < 0:
                raise ValueError("bad input")
        size = len(gas)
        gained = 0
        spent = 0
        for offset in range(laps):
                index = (start + offset) % size
                gained += gas[index]
                spent += cost[index]
        return gained, spent


__all__ = [
        "can_complete_circuit", "circuit_balance",
        "min_refuel_stops", "total_cost",
]
