from libcpp.vector cimport vector
from libcpp.utility cimport pair

ctypedef pair[short, unsigned int] dist_index_pair_t

cdef extern from "CircularBucketQueue.hpp" namespace "":
    cdef cppclass CircularBucketQueue:
        CircularBucketQueue(int max_weight)
        void push(const dist_index_pair_t& item)
        void pop()
        dist_index_pair_t& top()
        size_t size()
