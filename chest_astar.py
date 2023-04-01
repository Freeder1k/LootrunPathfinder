import math
import time

from astar import AStar

import config

teleports = {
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
    (910, 37, -413): (986, 78, -431)
}

class ChestPFinder(AStar):
    def __init__(self, start_pos, blockmap, timeout):
        self.start_pos = start_pos
        self.blockmap = blockmap
        (x, y, z) = start_pos
        self.min_pos = (x - config.MAX_ASTAR_SEARCH_RADIUS, y - config.MAX_ASTAR_SEARCH_RADIUS, z - config.MAX_ASTAR_SEARCH_RADIUS)
        self.max_pos = (x + config.MAX_ASTAR_SEARCH_RADIUS, y + config.MAX_ASTAR_SEARCH_RADIUS, z + config.MAX_ASTAR_SEARCH_RADIUS)
        self.timeout_time = int(time.time()) + timeout
        self.timed_out = False

    def in_wall(self, node):
        (px, py, pz) = node
        (minx, miny, minz) = self.min_pos
        (maxx, maxy, maxz) = self.max_pos
        return px == minx or px == maxx or py == miny or py == maxy or pz == minz or pz == maxz

    def outside(self, node):
        (px, py, pz) = node
        (minx, miny, minz) = self.min_pos
        (maxx, maxy, maxz) = self.max_pos
        return not (minx < px < maxx and miny < py < maxy and minz < pz < maxz)

    def is_air(self, node):
        # block = block_info.get_block(node[0], node[1], node[2])
        # return (block == 'air') or (block == 'chest')
        return self.blockmap.isPassable(node[0], node[1], node[2])

    def heuristic_cost_estimate(self, n1, n2):
        """computes the 'direct' distance between two (x,y,z) tuples"""
        (x1, y1, z1) = n1
        (x2, y2, z2) = n2
        return math.hypot(x2 - x1, y2 - y1, z2 - z1)

    def distance_between(self, n1, n2):
        """this method always returns 1, as two 'neighbors' are always adajcent"""
        return 1

    def neighbors(self, node):
        x, y, z = node
        neighbors = [n for n in
                     [(x - 1, y, z), (x + 1, y, z), (x, y - 1, z), (x, y + 1, z), (x, y, z - 1), (x, y, z + 1)]
                     if (not self.outside(n)) and (self.in_wall(n) or self.is_air(n))]
        if (x, y, z) in teleports:
            neighbors.append(teleports[(x, y, z)])
        return neighbors

    def is_goal_reached(self, current, goal) -> bool:
        if int(time.time()) > self.timeout_time:
            self.timed_out = True
            return True
        return current == goal

    def has_timed_out(self):
        return self.timed_out


def find_path(start_pos, end_pos, blockmap, timeout):
    pfinder = ChestPFinder(start_pos, blockmap, timeout)
    res = pfinder.astar(start_pos, end_pos)
    if pfinder.has_timed_out():
        res = None
    del pfinder
    return res
