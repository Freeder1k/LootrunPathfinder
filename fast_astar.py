import heapq
import time
from typing import TypeVar

import config
import util

T = TypeVar("T")

teleports = {
    (839, 42, -721): (877, 83, -818),
    (742, 145, -924): (740, 145, -924),
    (722, 141, -982): (764, 157, -974),
    (891, 85, -1114): (887, 85, -1118),
    (977, 96, -1175): (947, 90, -1042),
    (1355, 73, -1117): (1286, 107, -1042),
    (1291, 81, -863): (1291, 82, -854),
    (1234, 91, -1092): (1234, 106, -1035),
    (1234, 106, -1035): (1234, 91, -1092),
    (1210, 73, -1060): (1166, 85, -926),
    (1166, 85, -926): (1210, 73, -1060),
    (1242, 75, -957): (1222, 86, -986),
    (1222, 86, -986): (1242, 75, -957),
    (1223, 70, -1005): (1277, 83, -1049),
    (1233, 111, -1032): (1291, 80, -960),
    (1291, 80, -960): (1233, 111, -1032),
    (1248, 76, -938): (1258, 76, -926),
    (1258, 76, -926): (1248, 76, -938),
    (1291, 81, -864): (1291, 82, -853),
    (1291, 82, -853): (1291, 81, -864),
    (1291, 87, -772): (1292, 87, -708),
    (1292, 87, -708): (1291, 87, -772),
    (1318, 123, -463): (981, 73, -678),
    (1291, 87, -770): (1291, 87, -765),
    (1427, 120, -990): (1377, 143, -1038),
    (1170, 85, -1159): (1172, 85, -1161),
    (1172, 85, -1161): (1170, 85, -1159),
    (1283, 76, -1119): (1159, 135, -1090),
    (1090, 60, -675): (1052, 81, -658),
    (910, 37, -413): (987, 78, -430),
    (1153, 124, -271): (1153, 124, -266),
    (1155, 124, -257): (1091, 135, -343),
    (487, 94, -306): (492, 106, -308),
    (492, 106, -308): (487, 94, -306),
    (509, 94, -416): (507, 94, -416),
    (507, 94, -416): (509, 94, -416),
    (505, 83, -566): (505, 83, -570),
    (505, 83, -570): (505, 83, -566),
    (669, 77, -600): (672, 77, -600),
    (672, 77, -600): (669, 77, -600),
    (732, 101, -392): (732, 88, -397),
    (732, 88, -395): (732, 88, -392),
    (766, 58, -474): (828, 84, -439),
    (747, 63, -750): (844, 84, -661)
}


class PriorityQueue:
    def __init__(self):
        self.elements: list[tuple[int, T]] = []

    def empty(self) -> bool:
        return not self.elements

    def put(self, item: T, priority: int):
        heapq.heappush(self.elements, (priority, item))

    def pop(self) -> T:
        return heapq.heappop(self.elements)[1]

    def pop_prio(self) -> T:
        return heapq.heappop(self.elements)

    def heapify(self):
        heapq.heapify(self.elements)


class AstarTask:
    def __init__(self, start, include_path, blockmap, task_id=0, backwards_path=False):
        self._start = start
        self._timeout_time = 0
        self._timed_out = False
        self._next_goal = None
        self._next_nodes = PriorityQueue()
        self._next_nodes.put(start, 0)
        self._scanned = set()
        self._dists = {start: 0}
        self._include_path = include_path
        self._parents = {start: None}
        self._min_pos = tuple([x - config.MAX_ASTAR_SEARCH_RADIUS for x in start])
        self._max_pos = tuple([x + config.MAX_ASTAR_SEARCH_RADIUS for x in start])
        self._blockmap = blockmap
        self._close_teleports = {}
        self._id = task_id
        self._backwards_path = backwards_path
        if backwards_path:
            self._teleports = {v: k for k, v in teleports.items() if not (self._too_far(k) or self._too_far(v))}
        else:
            self._teleports = {k: v for k, v in teleports.items() if not (self._too_far(k) or self._too_far(v))}

    def _too_far(self, node):
        for i in range(3):
            if node[i] >= self._max_pos[i] or node[i] <= self._min_pos[i]:
                return True
        return False

    def _h(self, n):
        dist = util.astar_dist(n, self._next_goal)
        for tp, d in self._close_teleports.items():
            if d < dist:
                tp_dist = util.astar_dist(n, tp)
                dist = min(dist, tp_dist + d)
        return dist

    def _is_goal(self, n):
        # TODO automatically set timed out with extra thread and just check
        if int(time.time()) > self._timeout_time:
            self._timed_out = True
            util.dlog("Timeout for path from", self._start, "to", self._next_goal, "ID:", self._id)
            return True
        return n == self._next_goal

    def _get_neighbors(self, n):
        # TODO chunk skipping
        x, y, z = n
        neighbors = []

        cardinal = ((x + 1, y, z), (x, y, z + 1), (x - 1, y, z), (x, y, z - 1))
        cardinal_incl = [False, False, False, False]
        for i in range(4):
            if not self._too_far(cardinal[i]) and self._blockmap.isPassable(*cardinal[i]):
                neighbors.append((cardinal[i], 10))
                cardinal_incl[i] = True

        corners = ((x + 1, y, z - 1), (x + 1, y, z + 1), (x - 1, y, z + 1), (x - 1, y, z - 1))
        for i in range(4):
            if cardinal_incl[i - 1] and cardinal_incl[i] and self._blockmap.isPassable(*corners[i]):
                neighbors.append((corners[i], 14))

        for y_node in ((x, y - 1, z), (x, y + 1, z)):
            if not self._too_far(y_node) and self._blockmap.isPassable(*y_node):
                neighbors.append((y_node, 10))

        if n in self._teleports:
            neighbors.append((self._teleports[n], 10))

        return neighbors

    def _find_path(self):
        while not self._next_nodes.empty():
            current = self._next_nodes.pop()

            if current in self._scanned:
                continue
            self._scanned.add(current)

            if current in self._close_teleports:
                self._close_teleports.pop(current)
            if current in self._teleports and self._teleports[current] in self._close_teleports:
                self._close_teleports.pop(self._teleports[current])

            neighbors = self._get_neighbors(current)
            if len(neighbors) != 0:
                for node, cost in neighbors:
                    new_cost = self._dists[current] + cost
                    if node not in self._dists or new_cost < self._dists[node]:
                        self._dists[node] = new_cost
                        priority = new_cost + self._h(node)
                        self._next_nodes.put(node, priority)
                        if self._include_path:
                            self._parents[node] = current

            if self._is_goal(current):
                break

    def _recalculate_f_cost(self):
        self._next_nodes.elements = [(self._dists[node] + self._h(node), node)
                                     for cost, node in self._next_nodes.elements]
        self._next_nodes.heapify()

    def _init_close_tps(self):
        self._close_teleports = {}
        queue = PriorityQueue()
        for tp in self._teleports:
            tp_to = self._teleports[tp]
            if not (self._too_far(tp) or self._too_far(tp_to) or tp in self._scanned or tp_to in self._scanned):
                queue.put(tp, util.astar_dist(tp_to, self._next_goal))

        while not queue.empty():
            curr_d, curr_tp = queue.pop_prio()
            curr_tp_to = self._teleports[curr_tp]
            for tp, d in self._close_teleports.items():
                if d < curr_d:
                    tp_dist = util.astar_dist(curr_tp_to, tp)
                    curr_d = min(curr_d, tp_dist + d)
            self._close_teleports[curr_tp] = curr_d

    def run(self, timeout, *goals) -> dict[any, list] | None:
        paths = None
        if self._include_path:
            paths = {}
        for goal in goals:
            self._timed_out = False
            if goal not in self._scanned:
                if self._too_far(goal):
                    if self._include_path:
                        paths[goal] = None
                    util.log(goal, "is outside search range for", self._start)
                    continue
                self._next_goal = goal
                self._timeout_time = int(time.time()) + timeout
                self._recalculate_f_cost()
                self._init_close_tps()
                self._find_path()

            if self._include_path:
                if self._timed_out:
                    paths[goal] = None
                elif goal not in self._scanned:
                    util.log("No path from ", self._start, "to", self._next_goal, "found. ID:", self._id)
                    paths[goal] = None
                else:
                    paths[goal] = []
                    current = goal
                    failed = False
                    while current != self._start:
                        paths[goal].append(current)
                        if current in self._parents:
                            current = self._parents[current]
                        else:
                            util.log("Backtrace from", goal, "to", self._start, "failed. ID:", self._id)
                            failed = True
                            paths[goal] = None
                            break
                    if failed:
                        continue
                    paths[goal].append(self._start)
                    if not self._backwards_path:
                        paths[goal].reverse()

        return paths

    def get_dist(self, goal):
        if goal in self._scanned:
            return self._dists[goal]
        return -1


def is_reversible(path):
    for node in path:
        if node in teleports and teleports[node] not in teleports:
            return False
    return True


def static_h(p1, p2):
    teleport_dists = {}
    queue = PriorityQueue()
    for tp in teleports:
        queue.put(tp, util.astar_dist(teleports[tp], p2))

    while not queue.empty():
        curr_d, curr_tp = queue.pop_prio()
        curr_tp_to = teleports[curr_tp]
        for tp, d in teleport_dists.items():
            if d < curr_d:
                tp_dist = util.astar_dist(curr_tp_to, tp)
                curr_d = min(curr_d, tp_dist + d)
        teleport_dists[curr_tp] = curr_d
        # TODO redo pq for every tp??

    dist = util.astar_dist(p1, p2)
    for tp, d in teleport_dists.items():
        if d < dist:
            tp_dist = util.astar_dist(p1, tp)
            dist = min(dist, tp_dist + d)
    return dist
