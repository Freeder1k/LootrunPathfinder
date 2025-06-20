# cython: boundscheck=False, wraparound=False, cdivision=True
import time

cimport numpy as cnp
cimport cython
import numpy as np
from scipy.sparse import csr_array

from lootrun_pathfinder import util

# Initialize NumPy's C API
cnp.import_array()

cdef int[10][3] neighbor_offsets = [
    [-1, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1],  # cardinal directions
    [1, 0, 1], [1, 0, -1], [-1, 0, 1], [-1, 0, -1]  # diagonal directions
]

cdef bint near_ground(
        cnp.int32_t x, cnp.int32_t y, cnp.int32_t z,
        cnp.uint8_t[:, :, :] air_mask
) except -1:
    if y < 7:
        return True
    cdef int dy
    for dy in range(2, 6 + 1):
        if not air_mask[x, y - dy, z]:
            return True
    return False

cdef create_index(cnp.uint8_t[:,:,:] air_mask):
    cdef cnp.int32_t X, Y, Z, N, i
    X, Y, Z = air_mask.shape[0], air_mask.shape[1], air_mask.shape[2]
    N = 0

    # Count valid voxels
    for x in range(X):
        for y in range(Y):
            for z in range(Z):
                if air_mask[x, y, z]:
                    N += 1

    cdef cnp.int32_t[:,:,:] index = np.full((X, Y, Z), -1, dtype=np.int32)
    cdef cnp.int32_t[:, :] rev_index = np.empty((N, 3), dtype=np.int32)

    i = 0
    for x in range(X):
        for y in range(Y):
            for z in range(Z):
                if air_mask[x, y, z]:
                    rev_index[i, 0] = x
                    rev_index[i, 1] = y
                    rev_index[i, 2] = z
                    index[x, y, z] = i
                    i += 1

    return index, rev_index

cdef resolve_teleports(cnp.int32_t[:,:,:] index, cnp.int32_t N, dict teleports):
    cdef cnp.int32_t x0, y0, z0, x1, y1, z1, i, j
    teleport_list = np.full(N, -1, dtype=np.int32)

    for p0, p1 in teleports.items():
        x0, y0, z0 = p0.x - 416, p0.y, p0.z + 1200
        x1, y1, z1 = p1.x - 416, p1.y, p1.z + 1200
        if not (0 <= x0 < index.shape[0] and 0 <= y0 < index.shape[1] and 0 <= z0 < index.shape[2]
                and 0 <= x1 < index.shape[0] and 0 <= y1 < index.shape[1] and 0 <= z1 < index.shape[2]):
            continue
        i = index[x0, y0, z0]
        j = index[x1, y1, z1]
        if i == -1 or j == -1:
            continue
        teleport_list[i] = j

    return teleport_list


def build_graph(cnp.uint8_t[:,:,:] air_mask, dict teleports=None):
    cdef cnp.int32_t X, Y, Z, x0, y0, z0, x1, y1, z1, dx, dy, dz
    cdef cnp.int32_t N, alloc_size, n_offsets, n_tps
    cdef cnp.int32_t i, j, offset, teleport_to, cursor
    cdef cnp.uint8_t cost

    cdef cnp.int32_t[:,:,:] index
    cdef cnp.int32_t[:, :] rev_index
    cdef cnp.int32_t[:] teleport_list

    cdef cnp.uint8_t[:] data
    cdef cnp.int32_t[:] indices
    cdef cnp.int32_t[:] indptr

    X, Y, Z = air_mask.shape[0], air_mask.shape[1], air_mask.shape[2]
    util.log("Indexing valid blocks...")
    index, rev_index = create_index(air_mask)
    N = rev_index.shape[0]

    util.log("Resolving teleports...")
    if teleports is None:
        teleports = {}
    n_tps = len(teleports)
    teleport_list = resolve_teleports(index, N, teleports)


    util.log("Initializing arrays...")
    n_offsets = sizeof(neighbor_offsets) // sizeof(neighbor_offsets[0])

    alloc_size = N * n_offsets + n_tps

    data = np.empty(alloc_size, dtype=np.uint8)
    indices = np.empty(alloc_size, dtype=np.int32)
    indptr = np.empty(N + 1, dtype=np.int32)

    cursor = 0
    indptr[0] = 0

    util.log("Building graph...")
    start_time = time.time()

    for i in range(N):
        x0, y0, z0 = rev_index[i, 0], rev_index[i, 1], rev_index[i, 2]
        for offset in range(n_offsets):
            dx, dy, dz = neighbor_offsets[offset][0], neighbor_offsets[offset][1], neighbor_offsets[offset][2]
            x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
            if not (0 <= x1 < X and 0 <= y1 < Y and 0 <= z1 < Z):
                continue
            j = index[x1, y1, z1]
            if j == -1:
                continue
            indices[cursor] = j

            # Manually inlined cost function (cost(x0, y0, z0, dx, dy, dz, air_mask))
            if dy == 1:  # special cost for upward edges
                if near_ground(x0, y0, z0, air_mask):
                    cost = 20
                else:
                    cost = 40
            else:
                if dx == 0 or dz == 0:
                    cost = 10 # straight edges
                else:
                    cost = 14 # diagonal edges
            data[cursor] = cost

            cursor += 1

        # Handle teleports
        teleport_to = teleport_list[i]
        if teleport_to != -1:
            indices[cursor] = teleport_to
            data[cursor] = 1
            cursor += 1

        indptr[i + 1] = cursor

    util.log(f"Finished building graph. Speed: {N/(time.time() - start_time):.0f} blocks/s")

    graph = csr_array((data[:cursor], indices[:cursor], indptr), shape=(N, N))

    return graph, index, rev_index
