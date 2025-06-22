# --- Copied and adapted from SciPy (scipy/sparse/csgraph/_shortest_path.pyx) ---
# Source: https://github.com/scipy/scipy/blob/main/scipy/sparse/csgraph/_shortest_path.pyx
# License: BSD-3-Clause (https://github.com/scipy/scipy/blob/main/LICENSE.txt)
# Modified to fit my specific use case.

import warnings

cimport cython
import numpy as np
cimport numpy as np
from libcpp.pair cimport pair
from libcpp.queue cimport priority_queue
from scipy.sparse._sputils import (safely_cast_index_arrays)

np.import_array()


ctypedef unsigned int uint_t
ctypedef unsigned char uint8_t
ctypedef pair[short, uint_t] dist_index_pair_t
ctypedef priority_queue[dist_index_pair_t] dijkstra_queue_t

# copied from scipy source code
def dijkstra(csgraph, source_index=None,
             return_predecessors=False, limit=np.inf):
    if np.any(csgraph.data < 0):
        warnings.warn("Graph has negative weights: dijkstra will give "
                      "inaccurate results if the graph contains negative "
                      "cycles. Consider johnson or bellman_ford.")

    N = csgraph.shape[0]

    cdef int limitf = limit
    if limitf < 0:
        raise ValueError('limit must be >= 0')

    #------------------------------
    # initialize dist_matrix for output
    dist_matrix = np.full(N, -1, dtype=np.int16)
    dist_matrix[source_index] = 0

    #------------------------------
    # initialize predecessors for output
    if return_predecessors:
        predecessor_matrix = np.full(N, 0, dtype=np.uint32)
    else:
        predecessor_matrix = np.empty(0, dtype=np.uint32)

    csr_data = csgraph.data
    csr_indices, csr_indptr = safely_cast_index_arrays(csgraph, np.uint32, msg="csgraph")

    _dijkstra(source_index,
              csr_data, csr_indices, csr_indptr,
              dist_matrix, predecessor_matrix,
              limitf)

    if return_predecessors:
        return dist_matrix, predecessor_matrix
    else:
        return dist_matrix



@cython.boundscheck(False)
cdef int _dijkstra_scan_heap(dijkstra_queue_t &heap,
                         dist_index_pair_t v,
                         const uint8_t[:] csr_weights,
                         const uint_t[:] csr_indices,
                         const uint_t[:] csr_indptr,
                         short[:] dist_matrix,
                         uint_t[:] pred,
                         bint return_pred,
                         int limit) except -1:
    cdef:
        uint_t j
        uint_t j_current
        short next_val

    # v is a dist_index_pair_t popped from the queue
    # v.first: the distance of the vertex
    # v.second: index of the vertex
    for j in range(csr_indptr[v.second], csr_indptr[v.second + 1]):
        j_current = csr_indices[j]
        next_val = v.first + csr_weights[j]
        if next_val > limit:
            continue
        if 0 <= dist_matrix[j_current] and dist_matrix[j_current] <= next_val:
            continue
        dist_matrix[j_current] = next_val
        # The same vertex may be pushed multiple times to the queue, but
        # anything with suboptimal distance is ignored when poped
        heap.push(dist_index_pair_t(-next_val, j_current))
        if return_pred:
            pred[j_current] = v.second

    return 0


@cython.boundscheck(False)
cdef int _dijkstra(
            const int source_index,
            const uint8_t[:] csr_weights,
            const uint_t[:] csr_indices,
            const uint_t[:] csr_indptr,
            short[:] dist_matrix,
            uint_t[:] pred,
            int limit) except -1:
    cdef:
        uint_t N = dist_matrix.shape[0]
        uint_t i, j_source
        bint return_pred = (pred.shape[0] > 0)

        # pairs of {-distance, vertex index} will be pushed
        # to treat it as a min-heap instead of max-heap
        dijkstra_queue_t heap = dijkstra_queue_t()
        dist_index_pair_t v

    if return_pred and pred.shape[0] != N:
        raise RuntimeError(
            f"Invalid predecessors array shape {pred.shape}. Expected {(N,)}."
        )

    dist_matrix[source_index] = 0
    heap.push(dist_index_pair_t(0, source_index))

    while heap.size():
        v = heap.top()
        heap.pop()
        v.first = -v.first
        # Do not process v if its distance has been updated
        # after v was pushed to the queue, in which case
        # _dijkstra_scan_heap should have already been called with
        # the vertex v.second
        # This assures _dijkstra_scan_heap is only called once per vertex
        # and the total complexity is O(Mlog(M)) per source
        if 0 <= dist_matrix[v.second] and dist_matrix[v.second] < v.first :
            continue

        _dijkstra_scan_heap(heap, v, csr_weights, csr_indices, csr_indptr,
                            dist_matrix, pred, return_pred,
                            limit)

    return 0


def bellman_ford(csgraph, source_index=None,
             return_predecessors=False):
    if np.any(csgraph.data < 0):
        raise ValueError("Negative weights not supported by this implementation of Bellman-Ford.")

    N = csgraph.shape[0]

    #------------------------------
    # initialize dist_matrix for output
    dist_matrix = np.full(N, -1, dtype=np.int16)
    dist_matrix[source_index] = 0

    #------------------------------
    # initialize predecessors for output
    if return_predecessors:
        predecessor_matrix = np.full(N, 0, dtype=np.uint32)
    else:
        predecessor_matrix = np.empty(0, dtype=np.uint32)

    csr_data = csgraph.data
    csr_indices, csr_indptr = safely_cast_index_arrays(csgraph, np.uint32, msg="csgraph")

    _bellman_ford(source_index,
              csr_data, csr_indices, csr_indptr,
              dist_matrix, predecessor_matrix)

    if return_predecessors:
        return dist_matrix, predecessor_matrix
    else:
        return dist_matrix


@cython.boundscheck(False)
cdef int _bellman_ford(
            const int source_index,
            const uint8_t[:] csr_weights,
            const uint_t[:] csr_indices,
            const uint_t[:] csr_indptr,
            short[:] dist_matrix,
            uint_t[:] pred) except -1:

    cdef:
        uint_t N = dist_matrix.shape[0]
        bint return_pred = (pred.shape[0] > 0)
        bint updated
        short du, dv
        uint_t u, i, v, c
        uint8_t w

    for c in range(N - 1):
        updated = False
        for u in range(N):
            du = dist_matrix[u]
            if du == -1:
                continue
            for i in range(csr_indptr[u], csr_indptr[u+1]):
                v = csr_indices[i]
                w = csr_weights[i]
                dv = dist_matrix[v]
                if du + w < dv or dv == -1:
                    dist_matrix[v] = du + w
                    if return_pred:
                        pred[v] = u
                    updated = True
        if not updated:
            print(c)
            break  # early stopping if no update

    return 0

