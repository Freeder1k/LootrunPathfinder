import os
import sys
from typing import TypeVar


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import config
from lootrun_pathfinder.priority_queue import PriorityQueue

T = TypeVar("T")


def calculate_teleport_heuristics(goal: T, backwards, teleport_dict: dict[T: T]):
    """
    Create a reversed graph of all distances between teleport nodes where c(tp_to, tp_from)=0 so that we can run
     dijkstra to find the shortest distance from the goal to each teleport.
    """
    edges = {}

    nodes = {goal}
    nodes.update(teleport_dict.keys())
    nodes.update(teleport_dict.values())

    for node in nodes:
        dist_list = []
        if node in teleport_dict.values():
            for tp_from, tp_to in teleport_dict.items():
                if tp_to == node:
                    dist_list.append((tp_from, 0))
                    break
        else:
            dist_list = [(node_to, astar_dist(node, node_to, backwards)) for node_to in nodes]
        edges[node] = dist_list

    min_dists = dijkstra(nodes, edges, goal)

    return {node: dist for node, dist in min_dists.items() if node in teleport_dict.keys()}


def h(p1, p2, backwards=False, teleport_dict: dict[T: T] = None, teleport_dists=None):
    if teleport_dists is None:
        if teleport_dict is None:
            teleport_dict = config.TELEPORTS
        teleport_dists = calculate_teleport_heuristics(p2, backwards, teleport_dict)

    dist = astar_dist(p1, p2, backwards)
    for tp, d in teleport_dists.items():
        if d < dist:
            tp_dist = astar_dist(p1, tp, backwards)
            dist = min(dist, tp_dist + d)
    return dist

def astar_dist(p1, p2, backwards):
    x = abs(p2[0] - p1[0])
    y = p2[1] - p1[1]
    if (y <= 0) ^ backwards:
        y = abs(y)
    else:
        y = config.ASTAR_UP_COST * abs(y) / 10
    z = abs(p2[2] - p1[2])
    if x < z:
        return 10 * y + 14 * x + 10 * (z - x)
    else:
        return 10 * y + 14 * z + 10 * (x - z)


def dijkstra(nodes: set[T], edges: dict[T: list[tuple[T, int]]], source: T) -> dict[T: int]:
    dists = {source: 0}

    queue = PriorityQueue([(0, source)])
    scanned = set()

    while not queue.empty():
        curr_node = queue.pop()
        if curr_node not in scanned:
            for n, c in edges[curr_node]:
                d = dists[curr_node] + c
                if n not in dists or (n in dists and d < dists[n]):
                    dists[n] = d
                    queue.put(n, d)
            scanned.add(curr_node)

    for n in nodes:
        if n not in dists:
            dists[n] = -1
    return dists
