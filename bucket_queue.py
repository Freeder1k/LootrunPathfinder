class BucketQueue(object):
    def __init__(self, nbuckets):
        self.buckets = [set() for _ in range(nbuckets + 1)]
        self.size = nbuckets + 1
        self.top = 0
        self.empty = True

    def push(self, p, item):
        self.buckets[p % self.size].add(item)
        self.top = min(self.top, p)
        if self.empty:
            self.empty = False

    def update(self, p1, item, p2):
        self.buckets[p1 % self.size].remove(item)
        self.buckets[p2 % self.size].add(item)
        self.top = min(self.top, p2)

    def pop(self):
        k = self.top % self.size
        if self.buckets[k]:
            ret = (self.top, self.buckets[k].pop())
            if not self.buckets[k]:
                i = 0
                while i < self.size:
                    if self.buckets[self.top % self.size]:
                        break
                    i += 1
                    self.top += 1
                if i == self.size:
                    self.empty = True
            return ret
        return None, None

    def is_empty(self):
        return self.empty
