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


class AstarTask:
    def __init__(self, start: Node, graph: Graph, include_path: bool, task_id: int = 0):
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
        self._graph = graph
        self._timeout_time = 0
        self._timed_out_goals = set()
        self._next_nodes = PriorityQueue()
        self._next_nodes.put(start, 0)
        if include_path:
            self._data: dict[Node, NodeDataWithParent] = {start: NodeDataWithParent(0, False, start)}
        else:
            self._data: dict[Node, NodeData] = {start: NodeData(0, False)}
        self._include_path = include_path
        self._id = task_id

    def _is_scanned(self, n: Node) -> bool:
        return n in self._data and self._data[n].scanned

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
        while not self._next_nodes.empty():
            current = self._next_nodes.pop()

            if self._is_scanned(current):
                continue
            self._data[current].scanned = True

            curr_data = self._data[current]
            neighbors = self._graph.get_neighbors(current)
            for node, cost in neighbors:
                new_cost = curr_data.dist + cost
                if node not in self._data or new_cost < self._data[node].dist:
                    self._next_nodes.put(node, new_cost + self._graph.h(node, goal))
                    if self._include_path:
                        self._data[node] = NodeDataWithParent(new_cost, False, current)
                    else:
                        self._data[node] = NodeData(new_cost, False)

            if current == goal:
                return True

            if int(time.time()) > self._timeout_time:
                self._timed_out = True
                raise TimeoutException
        return False

    def _recalculate_f_cost(self, goal: Node):
        self._next_nodes = PriorityQueue(elements=[(self._data[node].dist + self._graph.h(node, goal), node)
                                                   for cost, node in self._next_nodes.elements])

    def run(self, timeout: int, *goals: Node) -> AstarTask:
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
            if not self._is_scanned(goal):
                self._recalculate_f_cost(goal)
                self._timeout_time = int(time.time()) + timeout
                try:
                    res = self._run_to(goal)
                    if res:
                        util.dlog(
                            f"Path from {self._start} to {goal} found. ID: {self._id} Progress: ({i+1}/{len(goals)})")
                    else:
                        util.elog(
                            f"No path from {self._start} to {goal} found. ID: {self._id} Progress: ({i+1}/{len(goals)})")
                except TimeoutException:
                    util.dlog(
                        f"Timeout for path from {self._start} to {goal} ID: {self._id} Progress: ({i+1}/{len(goals)})")
                    self._timed_out_goals.add(goal)

        return self

    def get_dist(self, goal: Node) -> int:
        """
        Get the distance to the goal. Do run(timeout, goal) to calculate this.
        Returns
        -------
        int
            The distance if the node was found or -1 otherwise.
        """
        if self._is_scanned(goal):
            return self._data[goal].dist
        return -1

    def get_path(self, goal: Node) -> list[Node] | None:
        """
        Get the path to the goal. Do run(timeout, goal) to calculate this.
        Returns
        -------
        list
            The path if the node was found or None otherwise.
        """
        if self._include_path and self._is_scanned(goal):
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
            path.reverse()
            return path
        else:
            return None
