import os
import sys
from typing import TypeVar, Any

from lootrun_pathfinder import config

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder.priority_queue import PriorityQueue

T = TypeVar("T")


def floyd_warshall(dist_matrix: list[list[int | float]]) -> list[list[int | float]]:
    #new_paths = {}
    node_count = len(dist_matrix)
    for k in range(node_count):
        for i in range(node_count):
            for j in range(node_count):
                if dist_matrix[i][j] > dist_matrix[i][k] + dist_matrix[k][j]:
                    """if dist_matrix[i][j] <= 4000:
                        if i not in new_paths:
                            new_paths[i] = {}
                        new_paths[i][j] = k"""
                    dist_matrix[i][j] = dist_matrix[i][k] + dist_matrix[k][j]
    return dist_matrix


def dijkstra(nodes: set[T], edges: dict[T: list[tuple[T, int | float]]], source: T) -> dict[T: int | float]:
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
