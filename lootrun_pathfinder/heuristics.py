import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder.point_3d import Point3D
from lootrun_pathfinder import algorithms


def calculate_teleport_heuristics(goal: Point3D, teleport_dict: dict[Point3D, Point3D], reverse: bool = False) -> dict[
    Point3D, int]:
    """
    Creates a reversed graph of all distances between teleport nodes where c(tp_to, tp_from)=0 and runs dijkstra to
     find the shortest distance from the goal to each teleport.
     Returns a dictionary of all keys in teleport_dict and their heuristic distance to the goal.
     If reverse is set to true the result is the distance *from* the goal. teleport_dict should be reversed too then.
    """
    edges = {}

    nodes = {goal}
    nodes.update(teleport_dict.keys())
    nodes.update(teleport_dict.values())

    edges[goal] = [(tp_to, tp_to.dist(goal) if not reverse else goal.dist(tp_to)) for tp_to in teleport_dict.values()]
    for tp_from in teleport_dict.keys():
        edges[tp_from] = [(tp_to, tp_to.dist(tp_from) if not reverse else tp_from.dist(tp_to))
                          for tp_to in teleport_dict.values()]
    for tp_from, tp_to in teleport_dict.items():
        edges[tp_to] = [(tp_from, 0)]

    min_dists = algorithms.dijkstra(nodes, edges, goal)

    return {node: dist for node, dist in min_dists.items() if node in teleport_dict.keys()}


def h(p1: Point3D, p2: Point3D, teleport_heuristics: dict[Point3D, int] = None, reverse: bool = False) -> int:
    """
    Calculate the heuristic distance between p1 and p2 taking teleports into account.
    Parameters
    ----------
    p1
        The start point.
    p2
        The goal point.
    reverse
        If the heuristic is calculated for a reverse path this should be set to True.
    teleport_heuristics
        A dictionary of the heuristic distance of each teleport to/from p2. Should be generated using
        calculate_teleport_heuristics(p2, teleports, reverse)
    Returns
    -------
    int
        The heuristic distance to/from p1 to p2. This value is the minimum cost possible for an astar path between these
         two points.
    """
    dist = p1.dist(p2) if not reverse else p2.dist(p1)

    if teleport_heuristics is not None:
        for tp, d in teleport_heuristics.items():
            if d < dist:
                tp_dist = p1.dist(tp) if not reverse else tp.dist(p1)
                dist = min(dist, tp_dist + d)
    return dist
