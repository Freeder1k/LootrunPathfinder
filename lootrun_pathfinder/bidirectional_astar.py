from __future__ import annotations

import os
import sys
import time
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import util
from lootrun_pathfinder.priority_queue import PriorityQueue
from lootrun_pathfinder.graph import Node, Graph


@dataclass
class NodeData:
    dist: int
    scanned: bool


@dataclass
class NodeDataWithParent(NodeData):
    parent: Node


class TimeoutException(Exception):
    pass


class BidirectionalAStarTask:
    def __init__(self, start: Node, f_graph: Graph, b_graph: Graph, include_path: bool, task_id: int = 0):
        """
        An A* instance that stores all relevant data so multiple path calculations from one start node are faster.
        Parameters
        ----------
        start
            The start node from which all paths are calculated.
        graph
            The graph to run A* on
        include_path
            If True then the parents for each node are stored and `get_path` returns a path
        task_id
            An optional task ID for debug logging.
        """
        self._start = start
        self._graphs = f_graph, b_graph
        self._timeout_time = 0
        self._timed_out_goals = set()
        self._next_nodes = PriorityQueue(), PriorityQueue()
        self._next_nodes[0].put(start, 0)
        self._found_goal_dists: dict[Node, int] = {}
        if include_path:
            self._node_data: tuple[dict[Node, NodeDataWithParent], dict[Node, NodeDataWithParent]] \
                = {start: NodeDataWithParent(0, False, start)}, {}
            self._found_goal_paths: dict[Node, list[Node]] = {}
        else:
            self._node_data: tuple[dict[Node, NodeData], dict[Node, NodeData]] = {start: NodeData(0, False)}, {}
        self._include_path = include_path
        self._id = task_id
        self._curr_min_dist = -1
        self._curr_min_fs = [-1, -1]
        self._curr_intersection: Node = None

    def _is_scanned(self, b: bool, n: Node) -> bool:
        return n in self._node_data[b] and self._node_data[b][n].scanned

    def _get_next_node(self, b):
        while True:
            if self._next_nodes[b].empty():
                return None
            self._curr_min_fs[b], next_node = self._next_nodes[b].pop_prio()
            if not self._is_scanned(b, next_node):
                return next_node

    def _add_open_node(self, b, node, dist, parent, goal):
        if node not in self._node_data[b] or dist < self._node_data[b][node].dist:
            self._next_nodes[b].put(node, dist + self._graphs[b].h(node, goal))
            if self._include_path:
                self._node_data[b][node] = NodeDataWithParent(dist, False, parent)
            else:
                self._node_data[b][node] = NodeData(dist, False)

    def _can_terminate(self):
        return self._curr_min_dist != -1 \
            and max(self._next_nodes[0].peak()[0], self._next_nodes[1].peak()[0]) >= self._curr_min_dist

    def _step(self, b: bool, goal: Node) -> bool:
        current = self._get_next_node(b)
        if current is None:
            return False

        self._node_data[b][current].scanned = True

        curr_data = self._node_data[b][current]
        neighbors = self._graphs[b].get_neighbors(current)
        for node, cost in neighbors:
            self._add_open_node(b, node, curr_data.dist + cost, current, goal)

        if self._is_scanned(not b, current):
            path_len = self._node_data[b][current].dist + self._node_data[not b][current].dist
            if self._curr_min_dist == -1 or self._curr_min_dist > path_len:
                self._curr_min_dist = path_len
                self._curr_intersection = current

        if self._can_terminate():
            return True

        if current == goal:
            self._curr_intersection = goal
            return True

        return False

    def _calculate_path(self, b: bool, start: Node, goal: Node) -> list[Node] | None:
        """
        Get the path to the goal.
        Returns
        -------
        list
            The path if the node was found or None otherwise.
        """
        path = []
        current = goal
        while current != start:
            path.append(current)
            if isinstance(self._node_data[b][current], NodeDataWithParent):
                current = self._node_data[b][current].parent
            else:
                util.elog("Backtrace from", goal, "to", self._start, "failed. ID:", self._id)
                return None
        path.append(start)
        if not b:
            path.reverse()

        return path

    def _run_to(self, goal: Node) -> bool:
        """
        Run A* from self._start to goal
        Returns
        -------
        bool
            True if a path was found, False if not.
        Raises
        -------
        `TimeoutException`
            If the execution time exceeds the timeout duration.
        """
        while True:
            if self._step(False, goal):
                break
            if self._next_nodes[0].empty():
                return False

            if self._step(True, self._start):
                break
            if self._next_nodes[1].empty():
                return False

            if int(time.time()) > self._timeout_time:
                self._timed_out = True
                raise TimeoutException

        self._found_goal_dists[goal] = self._curr_min_dist
        if self._include_path:
            f_path = self._calculate_path(False, self._start, self._curr_intersection)
            b_path = self._calculate_path(True, goal, self._curr_intersection)
            if f_path is None or b_path is None:
                return False
            self._found_goal_paths[goal] = list(f_path) + list(b_path[1:])

        return True

    def _recalculate_f_cost(self, goal: Node):
        self._next_nodes = (PriorityQueue(
            elements=[(self._node_data[0][node].dist + self._graphs[0].h(node, goal), node) for cost, node in
                      self._next_nodes[0].elements]),
                            PriorityQueue())

        self._next_nodes[1].put(goal, 0)

    def run(self, timeout: int, *goals: Node) -> BidirectionalAStarTask:
        """
        Run A* to the specified goal nodes with a timeout for each run.
        Parameters
        ----------
        timeout
            The timeout (in seconds) before the function stops searching for the current goal and goes to the next one.
        goals
            The goals to run A* to.
        """
        for i, goal in enumerate(goals):
            if not self._is_scanned(False, goal):
                self._recalculate_f_cost(goal)
                self._node_data[1].clear()
                if self._include_path:
                    self._node_data[1][goal] = NodeDataWithParent(0, False, goal)
                else:
                    self._node_data[1][goal] = NodeData(0, False)
                self._curr_min_dist = -1
                self._curr_min_fs = [-1, -1]
                self._curr_intersection: Node = None
                self._timeout_time = int(time.time()) + timeout
                try:
                    res = self._run_to(goal)
                    if res:
                        util.dlog(
                            f"Path from {self._start} to {goal} found. ID: {self._id} Progress: ({i + 1}/{len(goals)})")
                    else:
                        util.elog(
                            f"No path from {self._start} to {goal} found. ID: {self._id} Progress: ({i + 1}/{len(goals)})")
                except TimeoutException:
                    util.dlog(
                        f"Timeout for path from {self._start} to {goal} ID: {self._id} Progress: ({i + 1}/{len(goals)})")
                    self._timed_out_goals.add(goal)
            else:
                self._found_goal_dists[goal] = self._node_data[0][goal].dist
                if self._include_path:
                    self._found_goal_paths[goal] = list(self._calculate_path(False, self._start, goal))

        return self

    def get_dist(self, goal: Node) -> int:
        """
        Get the distance to the goal. Do run(timeout, goal) to calculate this.
        Returns
        -------
        int
            The distance if the node was found or -1 otherwise.
        """
        if goal in self._found_goal_dists:
            return self._found_goal_dists[goal]
        return -1

    def get_path(self, goal: Node) -> list[Node] | None:
        """
        Get the path to the goal. Do run(timeout, goal) to calculate this.
        Returns
        -------
        list
            The path if the node was found or None otherwise.
        """
        if self._include_path and goal in self._found_goal_paths:
            return self._found_goal_paths[goal]
        else:
            return None
