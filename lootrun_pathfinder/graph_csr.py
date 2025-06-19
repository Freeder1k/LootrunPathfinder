from typing import Iterator

import numpy as np
from scipy.sparse import load_npz, vstack, csr_array
from tqdm import tqdm

from lootrun_pathfinder import util, block_mask, config, algorithms
from lootrun_pathfinder.point_3d import Point3D
import lootrun_pathfinder.distances

from scipy.sparse import csgraph

from lootrun_pathfinder.cython_methods.build_graph import build_graph_cython

def near_ground(x, y, z, height, air_mask):
    for dy in range(2, height + 1):
        if not air_mask[x, y - dy, z]:
            return True
    return False


def cost(x0, y0, z0, dx, dy, dz, air_mask):
    if dy == 1:  # special cost for upward edges
        if near_ground(x0, y0, z0, 6, air_mask):
            return 20
        else:
            return 40
    else:
        if dx == 0 or dz == 0:  # straight edges
            return 10
        else:  # diagonal edges
            return 14

def resize_no_fill(arr, new_size):
    old_size = arr.size
    new_arr = np.empty(new_size, dtype=arr.dtype)
    new_arr[:old_size] = arr
    return new_arr

def _graph_generator(index, valid_voxels, air_mask, teleports=None) -> csr_array:
    X, Y, Z = index.shape
    N = len(valid_voxels)
    neighbor_offsets = [
        (-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1),  # cardinal directions
        (1, 0, 1), (1, 0, -1), (-1, 0, 1), (-1, 0, -1)  # diagonal directions
    ]
    if teleports is None:
        teleports = {}

    teleport_list = np.full(N, -1,  dtype=np.int32)
    for p1, p2 in teleports.items():
        x1, y1, z1 = p1.x - 416, p1.y, p1.z + 1200
        x2, y2, z2 = p2.x - 416, p2.y, p2.z + 1200
        if not(0 <= x1 < X and 0 <= y1 < Y and 0 <= z1 < Z
               and 0 <= x2 < X and 0 <= y2 < Y and 0 <= z2 < Z):
            continue
        i = index[x1, y1, z1]
        j = index[x2, y2, z2]
        teleport_list[i] = j
    util.log("Num tps:", sum(teleport_list) + N)

    alloc_size = N
    data = np.empty(alloc_size, dtype=np.uint8)
    indices = np.empty(alloc_size, dtype=np.int32)
    indptr = np.empty(N + 1, dtype=np.int32)

    cursor = 0  # insertion pointer
    indptr[0] = 0

    for i, (x0, y0, z0) in enumerate(tqdm(valid_voxels, desc="Building graph", unit="blocks")):
        for dx, dy, dz in neighbor_offsets:
            x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
            if not(0 <= x1 < X and 0 <= y1 < Y and 0 <= z1 < Z):
                continue
            j = index[x1, y1, z1]
            if j == -1:
                continue
            indices[cursor] = j
            data[cursor] = cost(x0, y0, z0, dx, dy, dz, air_mask)
            cursor += 1

        # Handle teleports
        teleport_to = teleport_list[i]
        if teleport_to != -1:
            indices[cursor] = teleport_to
            data[cursor] = 1
            cursor += 1

        indptr[i + 1] = cursor

        # Expand the arrays if necessary
        if cursor >= alloc_size - len(neighbor_offsets) - 1:
            alloc_size = int(alloc_size * 1.5)
            data = resize_no_fill(data, alloc_size)
            indices = resize_no_fill(indices, alloc_size)

    return csr_array(
        (data[:cursor], indices[:cursor], indptr),
        shape=(N, N)
    )

def _graph_generator2(index, valid_voxels, air_mask, teleports=None) -> csr_array:
    util.log("Building graph with Cython...")
    X, Y, Z = index.shape
    N = len(valid_voxels)
    if teleports is None:
        teleports = {}

    teleport_list = np.full(N, -1, dtype=np.int32)
    for p1, p2 in teleports.items():
        x1, y1, z1 = p1.x - 416, p1.y, p1.z + 1200
        x2, y2, z2 = p2.x - 416, p2.y, p2.z + 1200
        if not (0 <= x1 < X and 0 <= y1 < Y and 0 <= z1 < Z
                and 0 <= x2 < X and 0 <= y2 < Y and 0 <= z2 < Z):
            continue
        i = index[x1, y1, z1]
        j = index[x2, y2, z2]
        teleport_list[i] = j
    util.log("Num tps:", sum(teleport_list) + N)

    alloc_size = N
    data = np.empty(alloc_size, dtype=np.uint8)
    indices = np.empty(alloc_size, dtype=np.int32)
    indptr = np.empty(N + 1, dtype=np.int32)

    # Call the Cython function to build the graph
    data, indices, indptr = build_graph_cython(
        valid_voxels, index, data, indices, indptr, teleport_list,
        X, Y, Z, N, air_mask
    )

    return csr_array(
        (data, indices, indptr),
        shape=(N, N)
    )


def build_sparse_graph_streamed(air_mask, teleports=None):
    util.log("Indexing valid blocks...")
    index3d = np.full(air_mask.shape, -1, dtype=np.int32)
    valid_voxels = np.argwhere(air_mask).astype(np.int32)
    N = len(valid_voxels)
    # Map (x, y, z) → compact index
    index3d[valid_voxels[:, 0], valid_voxels[:, 1], valid_voxels[:, 2]] = np.arange(N, dtype=np.int32)

    graph = _graph_generator2(index3d, valid_voxels, air_mask, teleports)

    return graph, index3d


def calc_index(solid_mask):
    util.log("Indexing valid blocks...")
    index3d = np.full(solid_mask.shape, -1, dtype=np.int32)
    valid_voxels = np.argwhere(solid_mask)
    N = len(valid_voxels)
    # Map (x, y, z) → compact index
    index3d[valid_voxels[:, 0], valid_voxels[:, 1], valid_voxels[:, 2]] = np.arange(N, dtype=np.int32)

    print(index3d.shape)
    return index3d


class GraphCSR:
    def __init__(self, x1, x2, z1, z2, teleports: dict[Point3D, Point3D] = None,
                 graph: csr_array | str = None):
        """
        A precomputed `Graph` of the blocks in a specified area in a minecraft world using a compressed sparse row (CSR) format internally.
        Parameters
        ----------
        x1, x2, z1, z2 : int
            The coordinates of the corners of the area to build the graph for. These are expanded to fill out to chunk boundaries.
        teleports
            A dictionary of all teleports in the form {teleport_from: teleport_to}
        graph : csr_array | str
            If a `coo_matrix` is provided, it is used as the graph. If a string is provided, it is treated as a path to a `.npz` file to load the graph from.
            If neither is provided, the graph is built from the block mask.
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
        if graph is None:
            self.graph, self.node_index = build_sparse_graph_streamed(self.air_mask, self.teleports)
        elif isinstance(graph, str):
            self.graph = load_npz(graph)

        if self.node_index is None:
            self.node_index = calc_index(self.air_mask)

        util.log("Creating reverse index...")
        self.valid_voxels = np.argwhere(self.air_mask)
        self.reverse_index = np.full((self.N, 3), -1, dtype=np.int32)
        self.reverse_index[np.arange(self.N)] = self.valid_voxels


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
        distances, predecessors = csgraph.dijkstra(
            self.graph,
            directed=True,
            indices=[start_idx],
            return_predecessors=True,
            limit=limit
        )
        return distances[0], predecessors[0]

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
        distances = np.where(distances==np.inf, config.UNKNOWN_PATH_COST, distances)

        distances = {targets[i]: int(distances[i]) for i in range(len(targets))}

        paths = {}
        # convert predecessors to point3D paths
        for i, idx in enumerate(target_indices):
            if predecessors[idx] == -9999:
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

    def pairwise_shortest_paths(self, points: list[Point3D], limit=np.inf) -> tuple[list[list[int]], dict[Point3D, dict[Point3D, list[Point3D]]]]:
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
