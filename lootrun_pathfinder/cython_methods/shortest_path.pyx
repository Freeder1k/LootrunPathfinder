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
from libc.stdio cimport printf
from scipy.sparse._sputils import (safely_cast_index_arrays)

from tqdm import tqdm

np.import_array()


ctypedef unsigned int uint_t
ctypedef unsigned char uint8_t
ctypedef pair[short, uint_t] dist_index_pair_t
ctypedef priority_queue[dist_index_pair_t] dijkstra_queue_t

def dijkstra(csgraph, source_index,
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
                         uint8_t[:] active_nodes,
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
        if 0 <= dist_matrix[j_current] <= next_val:
            continue
        dist_matrix[j_current] = next_val
        active_nodes[j_current] = True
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

        uint8_t[:] active_nodes = np.zeros(N, dtype=np.uint8)

    if return_pred and pred.shape[0] != N:
        raise RuntimeError(
            f"Invalid predecessors array shape {pred.shape}. Expected {(N,)}."
        )

    dist_matrix[source_index] = 0
    heap.push(dist_index_pair_t(0, source_index))
    active_nodes[source_index] = True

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
        if not active_nodes[v.second]:
            continue

        _dijkstra_scan_heap(heap, v, csr_weights, csr_indices, csr_indptr,
                            dist_matrix, pred, return_pred,
                            active_nodes, limit)

    return 0


def astar(csgraph, source_index, target_indices, reverse_index,
             return_predecessors=False, limit=2147483647):
    if np.any(csgraph.data < 0):
        warnings.warn("Graph has negative weights: dijkstra will give "
                      "inaccurate results if the graph contains negative "
                      "cycles. Consider johnson or bellman_ford.")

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

    targets = np.array(sorted(target_indices,
                              key=lambda t: _astar_heuristic(source_index, t, reverse_index)),
                       dtype=np.uint32)

    _astar(source_index, targets, reverse_index,
              csr_data, csr_indices, csr_indptr,
              dist_matrix, predecessor_matrix,
           limit)

    if return_predecessors:
        return dist_matrix, predecessor_matrix
    else:
        return dist_matrix


@cython.boundscheck(False)
cdef short _astar_heuristic(const uint_t source_index, const uint_t target_index,
                            const int[:, :] rev_index) except -1:
    if source_index == target_index:
        return 0

    cdef:
        short x0, y0, z0
        short x1, y1, z1
        short dx, dy, dz

    x0, y0, z0 = rev_index[source_index][0], rev_index[source_index][1], rev_index[source_index][2]
    x1, y1, z1 = rev_index[target_index][0], rev_index[target_index][1], rev_index[target_index][2]

    dx = abs(x0 - x1)
    dy = y1 - y0
    dz = abs(z0 - z1)

    if dy < 0:
        dy = -dy * 20
    else:
        dy = dy * 40

    if dx < dz:
        return dy + dx * 14 + (dz - dx) * 10
    else:
        return dy + dz * 14 + (dx - dz) * 10

@cython.boundscheck(False)
cdef int _astar_scan_heap(dijkstra_queue_t &heap,
                         dist_index_pair_t v,
                         const uint_t target_index,
                         const int[:, :] rev_index,
                         const uint8_t[:] csr_weights,
                         const uint_t[:] csr_indices,
                         const uint_t[:] csr_indptr,
                         short[:] dist_matrix,
                         uint_t[:] pred,
                         bint return_pred,
                         uint8_t[:] active_nodes,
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
        next_val = dist_matrix[v.second] + csr_weights[j]
        if next_val > limit:
            continue
        if 0 <= dist_matrix[j_current] <= next_val:
            continue
        dist_matrix[j_current] = next_val
        if return_pred:
            pred[j_current] = v.second
        active_nodes[j_current] = True
        # The same vertex may be pushed multiple times to the queue, but
        # anything with suboptimal distance is ignored when popped
        next_val += _astar_heuristic(j_current, target_index, rev_index)
        if next_val > limit:
            continue # Don't bother pushing to heap if the goal is too far
        heap.push(dist_index_pair_t(-next_val, j_current))

    return 0


@cython.boundscheck(False)
cdef int _astar_recalculate_heap(dijkstra_queue_t &heap,
                         const uint_t target_index,
                         const int[:, :] rev_index,
                         const uint8_t[:] csr_weights,
                         const uint_t[:] csr_indices,
                         const uint_t[:] csr_indptr,
                         short[:] dist_matrix,
                         uint8_t[:] active_nodes,
                         int limit) except -1:
    cdef:
        uint_t i
        short next_val
        uint_t N = rev_index.shape[0]

    # Empty the heap
    cdef dijkstra_queue_t new_heap = dijkstra_queue_t()
    heap.swap(new_heap)

    # Recalculate the heap for the new target
    for i in range(N):
        if not active_nodes[i]:
            continue
        next_val = dist_matrix[i] + _astar_heuristic(i, target_index, rev_index)
        if next_val > limit:
            continue # Don't bother pushing to heap if the goal is too far
        heap.push(dist_index_pair_t(-next_val, i))


@cython.boundscheck(False)
cdef int _astar(
            const uint_t source,
            const uint_t[:] targets,
            const int[:, :] rev_index,
            const uint8_t[:] csr_weights,
            const uint_t[:] csr_indices,
            const uint_t[:] csr_indptr,
            short[:] dist_matrix,
            uint_t[:] pred,
            int limit) except -1:
    cdef:
        uint_t N = dist_matrix.shape[0]
        bint return_pred = (pred.shape[0] > 0)
        uint_t target_count = targets.shape[0]
        uint_t curr_target
        uint_t curr_target_idx
        uint_t i
        bint no_active

        # pairs of {-distance, vertex index} will be pushed
        # to treat it as a min-heap instead of max-heap
        dijkstra_queue_t heap = dijkstra_queue_t()
        dist_index_pair_t v

        uint8_t[:] active_nodes = np.zeros(N, dtype=np.uint8)

    if return_pred and pred.shape[0] != N:
        raise RuntimeError(
            f"Invalid predecessors array shape {pred.shape}. Expected {(N,)}."
        )

    dist_matrix[source] = 0
    heap.push(dist_index_pair_t(0, source))
    active_nodes[source] = True

    for curr_target_idx in tqdm(range(target_count), leave=False):
        curr_target = targets[curr_target_idx]

        if dist_matrix[curr_target] >= 0 and not active_nodes[curr_target]:
            # printf(b"Found target %d (%d) with distance %d\n",
            #        curr_target_idx, curr_target, dist_matrix[curr_target])
            continue

        _astar_recalculate_heap(heap, curr_target, rev_index,
                                csr_weights, csr_indices, csr_indptr,
                                dist_matrix, active_nodes,
                                limit)

        while heap.size():
            v = heap.top()
            heap.pop()
            # If v is not active anymore, a shorter distance to it was already found
            if not active_nodes[v.second]:
                continue
            active_nodes[v.second] = False

            _astar_scan_heap(heap, v, curr_target, rev_index,
                             csr_weights, csr_indices, csr_indptr,
                             dist_matrix, pred, return_pred,
                             active_nodes, limit)

            if v.second == curr_target:
                # printf(b"Found target %d (%d) with distance %d\n",
                #        curr_target_idx, curr_target, dist_matrix[curr_target])
                break


        if heap.size() == 0:
            # If there are no active nodes left, we can stop
            no_active = True
            for i in range(N):
                if active_nodes[i] != 0:
                    no_active = False
                    break
            if no_active:
                return 0
            # Otherwise we skip to the next target
            # printf(b"Skipped target %d (%d)\n", curr_target_idx, curr_target)
            continue

    return 0
