// CircularBucketQueue.hpp
#pragma once
#include <vector>
#include <utility>

class CircularBucketQueue {
public:
    using dist_index_pair_t = std::pair<short, unsigned int>;

    CircularBucketQueue(int max_weight);

    void push(const dist_index_pair_t& item);
    void pop();
    dist_index_pair_t& top();
    size_t size() const;

private:
    int num_buckets;
    int curr_bucket;
    size_t total_size;
    std::vector<std::vector<dist_index_pair_t>> buckets;
};
