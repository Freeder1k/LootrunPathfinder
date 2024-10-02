import heapq

from typing import TypeVar

T = TypeVar("T")


class PriorityQueue:
    def __init__(self, elements: list[tuple[int, T]] = None):
        if elements is None:
            self.elements = []
        else:
            self.elements = elements
            heapq.heapify(self.elements)

    def empty(self) -> bool:
        return not self.elements

    def put(self, item: T, priority: int):
        heapq.heappush(self.elements, (priority, item))

    def pop(self) -> T:
        return heapq.heappop(self.elements)[1]

    def pop_prio(self) -> tuple[int, T]:
        return heapq.heappop(self.elements)

    def peak(self) -> tuple[int, T] | None:
        if self.empty():
            return None
        return self.elements[0]

    def clear(self):
        self.elements = []
