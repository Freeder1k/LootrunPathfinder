import os
import sys
import time
from dataclasses import dataclass
from typing import TypeVar

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import config, heuristics, util
from lootrun_pathfinder.blockmap import Blockmap
from lootrun_pathfinder.priority_queue import PriorityQueue

T = TypeVar("T")

Node = tuple[int, int, int]


# TODO chunk based pre-heuristic

@dataclass
class NodeData:
    dist: int
    scanned: bool


@dataclass
class NodeDataWithParent(NodeData):
    parent: Node


class AstarTask:

    def __init__(self, start: Node, include_path: bool, block_map: Blockmap, task_id: int = 0,
                 backwards_path: bool = False):
        self._start = start
        self._timeout_time = 0
        self._timed_out = False
        self._next_goal = None
        self._next_nodes = PriorityQueue()
        self._next_nodes.put(start, 0)
        if include_path:
            self._data: dict[Node, NodeDataWithParent] = {start: NodeDataWithParent(0, False, start)}
        else:
            self._data: dict[Node, NodeData] = {start: NodeData(0, False)}
        self._timed_out_goals = set()
        self._include_path = include_path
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

    def _too_far(self, n: Node) -> bool:
        for i in range(3):
            if n[i] >= self._max_pos[i] or n[i] <= self._min_pos[i]:
                return True
        return False

    def _h(self, n: Node) -> int:
        return heuristics.h(n, self._next_goal, self._backwards_path, self._close_teleports, self._close_teleport_dists)

    def _is_goal(self, n: Node) -> bool:
        if int(time.time()) > self._timeout_time:
            self._timed_out = True
            util.dlog("Timeout for path from", self._start, "to", self._next_goal, "ID:", self._id)
            return True
        return n == self._next_goal

    def _is_scanned(self, n: Node) -> bool:
        return n in self._data and self._data[n].scanned

    def _get_neighbors(self, n: Node) -> list[tuple[Node, int]]:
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

        up = (x, y + 1, z)
        down = (x, y - 1, z)
        if not self._backwards_path:
            if not self._too_far(up) and self._blockmap.is_passable(*up):
                cost = config.ASTAR_UP_COST
                if not self._too_far(down) and self._blockmap.is_passable(*down):
                    neighbors.append((down, 10))
                    if config.ASTAR_BAD_HEIGHT > 2:
                        cost = config.ASTAR_BAD_HEIGHT_COST
                        for y_d in range(2, config.ASTAR_BAD_HEIGHT):
                            if self._too_far((x, y - y_d, z)) or not self._blockmap.is_passable(x, y - y_d, z):
                                cost = config.ASTAR_UP_COST
                                break
                neighbors.append((up, cost))
            elif not self._too_far(down) and self._blockmap.is_passable(*down):
                neighbors.append((down, 10))
        else:
            if not self._too_far(up) and self._blockmap.is_passable(*up):
                neighbors.append((up, 10))
            if not self._too_far(down) and self._blockmap.is_passable(*down):
                cost = config.ASTAR_UP_COST
                if config.ASTAR_BAD_HEIGHT > 2:
                    cost = config.ASTAR_BAD_HEIGHT_COST
                    for y_d in range(2, config.ASTAR_BAD_HEIGHT + 1):
                        if self._too_far((x, y - y_d, z)) or not self._blockmap.is_passable(x, y - y_d, z):
                            cost = config.ASTAR_UP_COST
                            break
                neighbors.append((down, cost))

        if n in self._close_teleports:
            neighbors.append((self._close_teleports[n], 10))

        return neighbors

    def _find_path(self):
        while not self._next_nodes.empty():
            current = self._next_nodes.pop()

            if self._is_scanned(current):
                continue
            self._data[current].scanned = True

            if current in self._close_teleport_dists:
                self._close_teleport_dists.pop(current)
            if current in self._close_teleports and self._close_teleports[current] in self._close_teleport_dists:
                self._close_teleport_dists.pop(self._close_teleports[current])

            curr_data = self._data[current]
            neighbors = self._get_neighbors(current)
            if len(neighbors) != 0:
                for node, cost in neighbors:
                    new_cost = curr_data.dist + cost
                    if node not in self._data or new_cost < self._data[node].dist:
                        priority = new_cost + self._h(node)
                        self._next_nodes.put(node, priority)
                        if self._include_path:
                            self._data[node] = NodeDataWithParent(new_cost, False, current)
                        else:
                            self._data[node] = NodeData(new_cost, False)

            if self._is_goal(current):
                break

    def _recalculate_f_cost(self):
        self._next_nodes = PriorityQueue(elements=[(self._data[node].dist + self._h(node), node)
                                                   for cost, node in self._next_nodes.elements])

    def run(self, timeout: int, *goals: Node):
        for goal in goals:
            self._timed_out = False
            if not self._is_scanned(goal):
                if self._too_far(goal):
                    util.log(goal, "is outside search range for", self._start)
                    continue
                self._next_goal = goal
                self._timeout_time = int(time.time()) + timeout
                self._recalculate_f_cost()
                self._close_teleport_dists = heuristics.calculate_teleport_heuristics(goal, self._backwards_path,
                                                                                      self._close_teleports)
                self._find_path()
                if self._timed_out:
                    self._timed_out_goals.add(goal)

    def get_dist(self, goal: Node) -> int:
        if self._is_scanned(goal):
            return self._data[goal].dist
        return -1

    def get_path(self, goal: Node) -> list[Node] | None:
        if not self._include_path or goal in self._timed_out_goals:
            return None
        if self._is_scanned(goal):
            path = []
            current = goal
            while current != self._start:
                path.append(current)
                if isinstance(self._data[current], NodeDataWithParent):
                    current = self._data[current].parent
                else:
                    util.elog("Backtrace from", goal, "to", self._start, "failed. ID:", self._id)
                    return None
            path.append(self._start)
            if not self._backwards_path:
                path.reverse()
            return path
        else:
            util.log("No path from ", self._start, "to", self._next_goal, "found. ID:", self._id)
            return None
