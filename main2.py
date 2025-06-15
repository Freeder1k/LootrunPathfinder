from multiprocessing import Lock

import numpy as np

from lootrun_pathfinder import block_manager, block_mask, util, config
from lootrun_pathfinder.graph_csr import build_sparse_graph_streamed
from scipy.sparse import save_npz, load_npz
from scipy.sparse.csgraph import dijkstra


def calc_index(solid_mask):
    X, Y, Z = solid_mask.shape

    index3d = np.full(solid_mask.shape, -1, dtype=np.int32)
    valid_voxels = np.argwhere(solid_mask)
    N = len(valid_voxels)
    # Map (x, y, z) → compact index
    index3d[valid_voxels[:, 0], valid_voxels[:, 1], valid_voxels[:, 2]] = np.arange(N, dtype=np.int32)

    return index3d


if __name__ == '__main__':
    block_manager.lock = Lock()
    # x_min = 838
    # x_max = 1062
    # z_min = -682
    # z_max = -422

    x_min = 433
    x_max = 1560
    z_min = -986
    z_max = -456

    x_min = (x_min >> 4) << 4
    x_max = ((x_max + 15) >> 4) << 4
    z_min = (z_min >> 4) << 4
    z_max = ((z_max + 15) >> 4) << 4

    mask = block_mask.build_block_mask(x_min, x_max, z_min, z_max)
    util.log("Mask shape:", mask.shape)
    graph, node_index = build_sparse_graph_streamed(mask, config.TELEPORTS)
    util.log("Graph has shape:", graph.shape)
    util.log("Number of edges:", graph.nnz)
    save_npz("data/graph.npz", graph)

    # graph = load_npz("data/graph.npz")
    # node_index = calc_index(mask)

    start_idx = node_index[909 - x_min, 100, -501 - z_min]
    end_idx = node_index[1025 - x_min, 100, -613 - z_min]
    util.log("Start index:", start_idx)
    util.log("End index:", end_idx)

    # graph: CSR matrix
    # start_idx, end_idx: integer node indices
    distances, pred = dijkstra(graph, directed=True, indices=[start_idx], return_predecessors=True, limit=5000)

    # Distance to one target:
    distance_to_target = distances[0][end_idx]
    util.log("Distance to target node:", distance_to_target / 10)

