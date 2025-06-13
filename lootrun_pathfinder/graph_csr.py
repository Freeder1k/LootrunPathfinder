import numpy as np
from scipy.sparse import coo_matrix
from tqdm import tqdm

from lootrun_pathfinder import util


def near_ground(x, y, z, height, solid_mask):
    for dy in range(2, height + 1):
        if not solid_mask[x, y - dy, z]:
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


def _graph_generator(index, valid_voxels, air_mask):
    X, Y, Z = index.shape
    N = len(valid_voxels)
    neighbor_offsets = [
        (-1, 0, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0), (0, 0, -1), (0, 0, 1),  # cardinal directions
        (1, 0, 1), (1, 0, -1), (-1, 0, 1), (-1, 0, -1)  # diagonal directions
    ]

    chunk_size = 20
    rows = np.empty(1 << chunk_size, dtype=np.int32)
    cols = np.empty(1 << chunk_size, dtype=np.int32)
    data = np.empty(1 << chunk_size, dtype=np.uint8)  # if your costs fit in 1 byte
    ptr = 0  # insertion pointer

    for i, (x0, y0, z0) in enumerate(tqdm(valid_voxels, desc="Building graph", unit="blocks")):
        for dx, dy, dz in neighbor_offsets:
            x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
            if 0 <= x1 < X and 0 <= y1 < Y and 0 <= z1 < Z:
                j = index[x1, y1, z1]
                if j != -1:
                    rows[ptr] = i
                    cols[ptr] = j
                    data[ptr] = cost(x0, y0, z0, dx, dy, dz, air_mask)
                    ptr += 1

        # flush every 2^chunk_size entries (account for up to 6 edges)
        if ptr > (1 << chunk_size) - len(neighbor_offsets):
            yield coo_matrix((data[:ptr].copy(), (rows[:ptr].copy(), cols[:ptr].copy())), shape=(N, N))
            ptr = 0

    # Yield remaining
    if ptr > 0:
        yield coo_matrix((data[:ptr], (rows[:ptr], cols[:ptr])), shape=(N, N))


def build_sparse_graph_streamed(air_mask):
    util.log("Indexing valid blocks...")
    index3d = np.full(air_mask.shape, -1, dtype=np.int32)
    valid_voxels = np.argwhere(air_mask)
    N = len(valid_voxels)
    # Map (x, y, z) → compact index
    index3d[valid_voxels[:, 0], valid_voxels[:, 1], valid_voxels[:, 2]] = np.arange(N, dtype=np.int32)

    partial_graphs = list(_graph_generator(index3d, valid_voxels, air_mask))

    util.log("Converting to graph CSR format...")
    full_graph = sum(partial_graphs).tocsr()  # Add batches together

    return full_graph, index3d
