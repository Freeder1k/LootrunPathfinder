import time
from typing import TypeVar

import config
import heuristics
import util
from priority_queue import PriorityQueue

T = TypeVar("T")


class AstarTask:
    def __init__(self, start, include_path, block_map, task_id=0, backwards_path=False):
        self._start = start
        self._timeout_time = 0
        self._timed_out = False
        self._next_goal = None
        self._next_nodes = PriorityQueue()
        self._next_nodes.put(start, 0)
        self._scanned = set()
        self._dists = {start: 0}    # TODO save reversibility in here so we dont have to save the path for dist_matrix calculation
        self._include_path = include_path
        self._parents = {start: None}
        self._min_pos = tuple([x - config.MAX_ASTAR_SEARCH_RADIUS for x in start])
        self._max_pos = tuple([x + config.MAX_ASTAR_SEARCH_RADIUS for x in start])
        self._blockmap = block_map
        self._close_teleport_dists = {}
        self._id = task_id
        self._backwards_path = backwards_path
        if backwards_path:
            self._close_teleports = {v: k for k, v in config.TELEPORTS.items() if
                                     not (self._too_far(k) or self._too_far(v))}
        else:
            self._close_teleports = {k: v for k, v in config.TELEPORTS.items() if
                                     not (self._too_far(k) or self._too_far(v))}

    def _too_far(self, node):
        for i in range(3):
            if node[i] >= self._max_pos[i] or node[i] <= self._min_pos[i]:
                return True
        return False

    def _h(self, n):
        return heuristics.h(n, self._next_goal, self._close_teleports, self._close_teleport_dists)

    def _is_goal(self, n):
        if int(time.time()) > self._timeout_time:
            self._timed_out = True
            util.dlog("Timeout for path from", self._start, "to", self._next_goal, "ID:", self._id)
            return True
        return n == self._next_goal

    def _get_neighbors(self, n):
        # TODO chunk.py skipping maybe
        x, y, z = n
        neighbors = []

        cardinal = ((x + 1, y, z), (x, y, z + 1), (x - 1, y, z), (x, y, z - 1))
        cardinal_incl = [False, False, False, False]
        for i in range(4):
            if not self._too_far(cardinal[i]) and self._blockmap.is_passable(*cardinal[i]):
                neighbors.append((cardinal[i], 10))
                cardinal_incl[i] = True

        corners = ((x + 1, y, z - 1), (x + 1, y, z + 1), (x - 1, y, z + 1), (x - 1, y, z - 1))
        for i in range(4):
            if cardinal_incl[i - 1] and cardinal_incl[i] and self._blockmap.is_passable(*corners[i]):
                neighbors.append((corners[i], 14))

        for y_node in ((x, y - 1, z), (x, y + 1, z)):
            if not self._too_far(y_node) and self._blockmap.is_passable(*y_node):
                neighbors.append((y_node, 10))

        if n in self._close_teleports:
            neighbors.append((self._close_teleports[n], 10))

        return neighbors

    def _find_path(self):
        while not self._next_nodes.empty():
            current = self._next_nodes.pop()

            if current in self._scanned:
                continue
            self._scanned.add(current)

            if current in self._close_teleport_dists:
                self._close_teleport_dists.pop(current)
            if current in self._close_teleports and self._close_teleports[current] in self._close_teleport_dists:
                self._close_teleport_dists.pop(self._close_teleports[current])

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
        self._next_nodes = PriorityQueue(elements=[(self._dists[node] + self._h(node), node)
                                                   for cost, node in self._next_nodes.elements])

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
                self._close_teleport_dists = heuristics.calculate_teleport_heuristics(goal, self._close_teleports)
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

    def get_path(self, goal):
        if self._include_path and goal in self._scanned:
            path = []
            current = goal
            while current != self._start:
                path.append(current)
                if current in self._parents:
                    current = self._parents[current]
                else:
                    util.log("Backtrace from", goal, "to", self._start, "failed. ID:", self._id)
                    return None
            path.append(self._start)
            if not self._backwards_path:
                path.reverse()
            return path
        else:
            return None

    def is_reversible(self, path):
        for node in path:
            if node in self._close_teleports and self._close_teleports[node] not in self._close_teleports:
                return False
        return True
