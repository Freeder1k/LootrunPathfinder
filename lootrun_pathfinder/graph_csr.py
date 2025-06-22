import numpy as np
from scipy.sparse import csgraph
from tqdm import tqdm

import lootrun_pathfinder.distances
from lootrun_pathfinder import util, block_mask, config, algorithms
from lootrun_pathfinder.cython_methods.build_graph import build_graph
from lootrun_pathfinder.cython_methods.dijkstra import dijkstra
from lootrun_pathfinder.point_3d import Point3D


class GraphCSR:
    def __init__(self, x1, x2, z1, z2, teleports: dict[Point3D, Point3D] = None):
        """
        A precomputed `Graph` of the blocks in a specified area in a minecraft world using a compressed sparse row (CSR) format internally.
        Parameters
        ----------
        x1, x2, z1, z2 : int
            The coordinates of the corners of the area to build the graph for. These are expanded to fill out to chunk boundaries.
        teleports
            A dictionary of all teleports in the form {teleport_from: teleport_to}
        """
        self.teleports = teleports if teleports is not None else {}

        self.x_min = min(x1, x2)
        self.x_max = max(x1, x2)
        self.z_min = min(z1, z2)
        self.z_max = max(z1, z2)

        self.x_min = (self.x_min >> 4) << 4
        self.x_max = ((self.x_max + 15) >> 4) << 4
        self.z_min = (self.z_min >> 4) << 4
        self.z_max = ((self.z_max + 15) >> 4) << 4

        util.log("Building block mask...")
        self.air_mask = block_mask.build_block_mask(self.x_min, self.x_max, self.z_min, self.z_max)

        self.N = len(np.argwhere(self.air_mask))

        self.node_index = None
        relative_tps = {Point3D(p0.x - self.x_min, p0.y, p0.z - self.z_min):
                            Point3D(p1.x - self.x_min, p1.y, p1.z - self.z_min)
                        for p0, p1 in self.teleports.items()}
        self.graph, self.node_index, self.reverse_index = build_graph(self.air_mask, relative_tps)

    def dijkstra(self, start: Point3D, limit=np.inf) -> tuple[np.ndarray, np.ndarray]:
        """
        Run Dijkstra's algorithm on the graph starting from a given point.
        Parameters
        ----------
        start : Point3D
            The starting point for the pathfinding.
        limit : int
            The maximum distance to go.
        Returns
        -------
        tuple[np.ndarray, np.ndarray]
            A tuple containing the distances from the start point to all other points and the predecessor indices.
        """
        start_idx = self.point_to_index(start)
        distances, predecessors = dijkstra(
            self.graph,
            source_index=start_idx,
            return_predecessors=True,
            limit=limit
        )
        return distances, predecessors

    def shortest_paths(self, start: Point3D, targets: list[Point3D], limit=np.inf) -> tuple[
        dict[Point3D, int], dict[Point3D, list[Point3D]]]:
        """
        Run Dijkstra's algorithm on the graph starting from a given point to multiple targets.
        Parameters
        ----------
        start : Point3D
            The starting point for the pathfinding.
        targets : list[Point3D]
            A list of target points to find the shortest paths to.
        limit : int
            The maximum distance to go.
        Returns
        -------
        tuple[dict[Point3D, int], dict[Point3D, list[Point3D]]]
            A tuple containing a dictionary of distances from the start point to each target and a dictionary of paths from the start point to each target.
        """
        start_idx = self.point_to_index(start)

        distances, predecessors = self.dijkstra(start, limit)

        target_indices = [self.point_to_index(target) for target in targets]

        distances = distances[target_indices]
        distances = np.where(distances == np.inf, config.UNKNOWN_PATH_COST, distances)

        distances = {targets[i]: int(distances[i]) for i in range(len(targets))}

        paths = {}
        # convert predecessors to point3D paths
        for i, idx in enumerate(target_indices):
            if predecessors[idx] == 0:
                paths[targets[i]] = []
                continue

            path = []
            current_idx = idx
            while current_idx != start_idx:
                path.append(self.index_to_point(current_idx))
                current_idx = predecessors[current_idx]
            path.append(start)
            path.reverse()
            paths[targets[i]] = path

        return distances, paths

    def pairwise_shortest_paths(self, points: list[Point3D], limit=np.inf) -> tuple[
        list[list[int]], dict[Point3D, dict[Point3D, list[Point3D]]]]:
        """
        Calculate the shortest paths between all pairs of points in a list.
        Parameters
        ----------
        points : list[Point3D]
            A list of points to calculate the shortest paths between.
        limit : int
            The maximum distance to go.
        Returns
        -------
        tuple[list[list[int]], dict[Point3D, dict[Point3D, list[Point3D]]]
            A tuple containing a distance matrix and a dictionary of paths.
        """
        all_dists = {}
        all_paths = {}
        for i in tqdm(range(len(points)), desc="Finding shortest paths"):
            start = points[i]
            distances, paths = self.shortest_paths(start, points, limit)
            all_dists[start] = distances
            all_paths[start] = paths

        dist_matrix = algorithms.floyd_warshall(
            [[all_dists[p1][p2] if all_dists[p1][p2] >= 0 else config.UNKNOWN_PATH_COST
              for p2 in points]
             for p1 in points])

        util.log("Writing distance matrix to tsp files.")
        lootrun_pathfinder.distances.save_as_tsp(dist_matrix)

        return dist_matrix, all_paths

    def node_count(self) -> int:
        """Get the amount of nodes in the graph."""
        return self.N

    def point_to_index(self, point: Point3D) -> int:
        """
        Convert a Point3D to its corresponding index in the graph.
        """
        x = point.x - self.x_min
        z = point.z - self.z_min

        idx = self.node_index[x, point.y, z]
        if idx == -1:
            raise ValueError(f"Point {point} {x, z} is not a passable block.")
        return idx

    def index_to_point(self, index: int) -> Point3D:
        """
        Convert an index in the graph to its corresponding Point3D.
        """
        if index < 0 or index >= self.N:
            raise IndexError("Index out of bounds.")

        x, y, z = self.reverse_index[index]

        return Point3D(x + self.x_min, y, z + self.z_min)
