// CircularBucketQueue.cpp
#include "CircularBucketQueue.hpp"
#include <stdexcept>

CircularBucketQueue::CircularBucketQueue(int max_weight)
    : num_buckets(max_weight + 1),
      curr_bucket(0),
      total_size(0),
      buckets(max_weight + 1)
{}

void CircularBucketQueue::push(const dist_index_pair_t& item) {
    int bucket_idx = item.first % num_buckets;
    buckets[bucket_idx].push_back(item);
    total_size++;
}

void CircularBucketQueue::pop() {
    if (total_size == 0) throw std::out_of_range("pop from empty queue");

    while (buckets[curr_bucket].empty()) {
        curr_bucket = (curr_bucket + 1);
        if (curr_bucket >= num_buckets) {
            curr_bucket = 0; // wrap around to the first bucket
        }
    }

    buckets[curr_bucket].pop_back();
    total_size--;
}

CircularBucketQueue::dist_index_pair_t& CircularBucketQueue::top() {
    if (total_size == 0) throw std::out_of_range("top from empty queue");

    while (buckets[curr_bucket].empty()) {
        curr_bucket = (curr_bucket + 1);
        if (curr_bucket >= num_buckets) {
            curr_bucket = 0; // wrap around to the first bucket
        }
    }

    return buckets[curr_bucket].back();
}

size_t CircularBucketQueue::size() const {
    return total_size;
}
