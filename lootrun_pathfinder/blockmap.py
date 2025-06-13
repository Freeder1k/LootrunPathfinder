import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import heuristics, config, block_manager
from lootrun_pathfinder.point_3d import Point3D
from lootrun_pathfinder.graph import Graph


class Blockmap(Graph):
    def __init__(self, teleports: dict[Point3D, Point3D] = None,
                 teleport_heuristics: dict[Point3D, dict[Point3D, int]] = None, reverse: bool = False):
        """
        A `Graph` of the blocks in a minecraft world.
        Parameters
        ----------
        teleports
            A dictionary of all teleports in the form {teleport_from: teleport_to}
        teleport_heuristics
            A dictionary of the teleport heuristic for POI in the form {poi: {teleport_from, h_cost}}
             (see `heuristics.calculate_teleport_heuristics`)
        reverse
            If everything should be calculated in reverse (teleports has to be reverse beforehand)
        """
        self.teleports = teleports if teleports is not None else {}
        self.teleport_heuristics = teleport_heuristics
        self.reverse = reverse

    def get_neighbors(self, p: Point3D) -> list[tuple[Point3D, int]]:
        neighbors = []

        cardinal = (p.transposed(dx=1), p.transposed(dz=1), p.transposed(dx=-1), p.transposed(dz=-1))
        cardinal_incl = [False, False, False, False]
        for i, n in enumerate(cardinal):
            if block_manager.is_passable(n):
                neighbors.append((n, 10))
                cardinal_incl[i] = True

        corners = (p.transposed(dx=1, dz=-1), p.transposed(dx=1, dz=1), p.transposed(dx=-1, dz=1),
                   p.transposed(dx=-1, dz=-1))
        for i, c in enumerate(corners):
            if cardinal_incl[i - 1] and cardinal_incl[i] and block_manager.is_passable(c):
                neighbors.append((c, 14))

        up = p.transposed(dy=1)
        down = p.transposed(dy=-1)
        if not self.reverse:
            if block_manager.is_passable(up):
                cost = config.PATHFINDING_UP_COST
                if block_manager.is_passable(down):
                    neighbors.append((down, 10))
                    if config.PATHFINDING_BAD_HEIGHT > 2:
                        cost = config.PATHFINDING_BAD_HEIGHT_COST
                        for y_d in range(2, config.PATHFINDING_BAD_HEIGHT):
                            c_pos = p.transposed(dy=-y_d)
                            if not block_manager.is_passable(c_pos):
                                cost = config.PATHFINDING_UP_COST
                                break
                neighbors.append((up, cost))
            elif block_manager.is_passable(down):
                neighbors.append((down, 10))
        else:
            if block_manager.is_passable(up):
                neighbors.append((up, 10))
            if block_manager.is_passable(down):
                cost = config.PATHFINDING_UP_COST
                if config.PATHFINDING_BAD_HEIGHT > 2:
                    cost = config.PATHFINDING_BAD_HEIGHT_COST
                    for y_d in range(2, config.PATHFINDING_BAD_HEIGHT + 1):
                        c_pos = p.transposed(dy=-y_d)
                        if not block_manager.is_passable(c_pos):
                            cost = config.PATHFINDING_UP_COST
                            break
                neighbors.append((down, cost))

        if p in self.teleports:
            neighbors.append((self.teleports[p], 10))

        return neighbors

    # TODO chunk based pre-heuristic
    def h(self, n1, n2) -> int:
        if n2 not in self.teleport_heuristics:
            self.teleport_heuristics[n2] = heuristics.calculate_teleport_heuristics(n2, self.teleports, self.reverse)
        return heuristics.h(n1, n2, self.teleport_heuristics[n2], self.reverse)

    def node_count(self) -> int:
        return block_manager.chunk_count()
