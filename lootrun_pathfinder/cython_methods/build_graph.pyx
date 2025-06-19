# cython: boundscheck=False, wraparound=False
import numpy as np
import time
from tqdm import tqdm
cimport numpy as cnp
cimport cython

# Initialize NumPy's C API
cnp.import_array()

cdef int[10][3] neighbor_offsets = [
    [-1, 0, 0], [1, 0, 0], [0, -1, 0], [0, 1, 0], [0, 0, -1], [0, 0, 1],  # cardinal directions
    [1, 0, 1], [1, 0, -1], [-1, 0, 1], [-1, 0, -1]  # diagonal directions
]

def near_ground(int x, int y, int z, int height, cnp.ndarray[cnp.uint8_t, ndim=3] air_mask):
    for dy in range(2, height + 1):
        if not air_mask[x, y - dy, z]:
            return True
    return False

def cost(int x0, int y0, int z0, int dx, int dy, int dz, cnp.ndarray[cnp.uint8_t, ndim=3] air_mask):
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

def resize_no_fill(cnp.ndarray arr, int new_size):
    cdef int old_size = arr.size
    cdef cnp.ndarray new_arr = np.empty(new_size, dtype=arr.dtype)
    new_arr[:old_size] = arr
    return new_arr

@cython.boundscheck(False)
@cython.wraparound(False)
def build_graph_cython(cnp.ndarray[cnp.int32_t, ndim=2] valid_voxels,
                       cnp.ndarray[cnp.int32_t, ndim=3] index,
                       cnp.ndarray[cnp.uint8_t, ndim=1] data,
                       cnp.ndarray[cnp.int32_t, ndim=1] indices,
                       cnp.ndarray[cnp.int32_t, ndim=1] indptr,
                       cnp.ndarray[cnp.int32_t, ndim=1] teleport_list,
                       int X, int Y, int Z, int N,
                       cnp.ndarray[cnp.uint8_t, ndim=3] air_mask):
    cdef int i, cursor, alloc_size, x0, y0, z0, x1, y1, z1, j
    cdef int dx, dy, dz, teleport_to

    cursor = 0
    alloc_size = data.shape[0]
    indptr[0] = 0

    # progress_bar = tqdm(total=N, desc="Building graph", unit="blocks")
    report_interval = 1 << 18

    for i in tqdm(range(N), desc="Building graph", unit="blocks"):
        x0, y0, z0 = valid_voxels[i]
        for offset in range(len(neighbor_offsets)):
            dx, dy, dz = neighbor_offsets[offset][0], neighbor_offsets[offset][1], neighbor_offsets[offset][2]
            x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
            if not (0 <= x1 < X and 0 <= y1 < Y and 0 <= z1 < Z):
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

        # if (i & (report_interval - 1)) == 0:
        #     progress_bar.update(report_interval)

    return data[:cursor], indices[:cursor], indptr