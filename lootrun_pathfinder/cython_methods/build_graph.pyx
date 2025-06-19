# cython: boundscheck=False, wraparound=False
import time

cimport numpy as cnp
cimport cython
import numpy as np

# Initialize NumPy's C API
cnp.import_array()

cdef int[10][3] neighbor_offsets = [
    [-1, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1],  # cardinal directions
    [1, 0, 1], [1, 0, -1], [-1, 0, 1], [-1, 0, -1]  # diagonal directions
]

@cython.boundscheck(False)
@cython.wraparound(False)
cdef bint near_ground(
        cnp.int32_t x, cnp.int32_t y, cnp.int32_t z,
        cnp.uint8_t[:, :, :] air_mask
):
    if y < 7:
        return True
    cdef int dy
    for dy in range(2, 6 + 1):
        if not air_mask[x, y - dy, z]:
            return True
    return False

@cython.boundscheck(False)
@cython.wraparound(False)
def build_graph_cython(
        cnp.int32_t[:, :] valid_voxels,
        cnp.int32_t[:, :, :] index,
        cnp.int32_t[:] teleport_list,
        cnp.uint8_t[:, :, :] air_mask
):
    cdef cnp.int32_t X, Y, Z, x0, y0, z0, x1, y1, z1, dx, dy, dz
    cdef int N, alloc_size, n_offsets, n_tps
    cdef int i, j, teleport_to, cursor
    cdef cnp.uint8_t cost

    X, Y, Z = index.shape[0], index.shape[1], index.shape[2]
    N = len(valid_voxels)
    n_offsets = len(neighbor_offsets)

    n_tps = 0
    for i in range(N):
        if teleport_list[i] != -1:
            n_tps += 1

    alloc_size = N * n_offsets + n_tps

    cdef cnp.uint8_t[:] data = np.empty(alloc_size, dtype=np.uint8)
    cdef cnp.int32_t[:] indices = np.empty(alloc_size, dtype=np.int32)
    cdef cnp.int32_t[:] indptr = np.empty(N + 1, dtype=np.int32)

    cursor = 0
    indptr[0] = 0

    start_time = time.time()

    for i in range(N):
        x0, y0, z0 = valid_voxels[i, 0], valid_voxels[i, 1], valid_voxels[i, 2]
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
                    cost = <cnp.uint8_t> 20
                else:
                    cost = <cnp.uint8_t> 40
            else:
                if dx == 0 or dz == 0:
                    cost = <cnp.uint8_t> 10 # straight edges
                else:
                    cost = <cnp.uint8_t> 14 # diagonal edges
            data[cursor] = cost

            cursor += 1

        # Handle teleports
        teleport_to = teleport_list[i]
        if teleport_to != -1:
            indices[cursor] = teleport_to
            data[cursor] = 1
            cursor += 1

        indptr[i + 1] = cursor

    print(f"Speed: {N/(time.time() - start_time)} blocks/s")

    return data[:cursor], indices[:cursor], indptr
