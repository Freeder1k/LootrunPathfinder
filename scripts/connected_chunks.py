import json
import math
import sys

from astar import AStar

import blockmap


class _ChunkPFinder(AStar):
    def __init__(self, start_pos, blockmap1):
        self.start_pos = start_pos
        self.blockmap1 = blockmap1
        (x, y, z) = start_pos
        self.min_pos = (x - 20, y - 20, z - 20)
        self.max_pos = (x + 20, y + 20, z + 20)

    def in_wall(self, node):
        (px, py, pz) = node
        (minx, miny, minz) = self.min_pos
        (maxx, maxy, maxz) = self.max_pos
        return px == minx or px == maxx or py == miny or py == maxy or pz == minz or pz == maxz

    def outside(self, node):
        (px, py, pz) = node
        (minx, miny, minz) = self.min_pos
        (maxx, maxy, maxz) = self.max_pos
        return not (minx < px < maxx and miny < py < maxy and minz < pz < maxz)

    def is_air(self, node):
        # block = block_info.get_block(node[0], node[1], node[2])
        # return (block == 'air') or (block == 'chest')
        return self.blockmap1.is_passable(node[0], node[1], node[2])

    def heuristic_cost_estimate(self, n1, n2):
        """computes the 'direct' distance between two (x,y,z) tuples"""
        (x1, y1, z1) = n1
        (x2, y2, z2) = n2
        return math.hypot(x2 - x1, y2 - y1, z2 - z1)

    def distance_between(self, n1, n2):
        """this method always returns 1, as two 'neighbors' are always adajcent"""
        return 1

    def neighbors(self, node):
        x, y, z = node
        neighbors = [n for n in
                     [(x - 1, y, z), (x + 1, y, z), (x, y - 1, z), (x, y + 1, z), (x, y, z - 1), (x, y, z + 1)]
                     if (not self.outside(n)) and (not self.in_wall(n)) and self.is_air(n)]
        return neighbors


def _find_path(start_pos, end_pos, blockmap1):
    pfinder = _ChunkPFinder(start_pos, blockmap1)
    res = pfinder.astar(start_pos, end_pos)
    del pfinder
    if res is None:
        return None
    else:
        return list(res)


def get_center(chunk_pos):
    return tuple([p * 16 + 8 for p in chunk_pos])


def _is_close(path):
    if path is None:
        return False
    else:
        return len(list(path)) < 20


def calculate_connected_chunks(blockmap1):
    chunks = set(blockmap1.loaded_chunks())
    chunk_count = blockmap1.chunkCount()
    chunk_dists = {}
    i = 0
    total = len(chunks)
    print(total)
    for chunk in chunks:
        # print("chunk.py:", chunk.py)
        sys.stdout.write("\r" + str(100 * i / total) + "%")
        i += 1
        for y in range(16):
            (x, z) = chunk
            section = (x, y, z)
            center = get_center((x, y, z))
            chunk_dists[section] = {}
            if blockmap1.is_passable(*center):
                for n in [(x - 1, y, z), (x + 1, y, z), (x, y - 1, z), (x, y + 1, z), (x, y, z - 1), (x, y, z + 1)]:
                    if blockmap1.is_passable(*get_center(n)):
                        if n in chunk_dists:
                            if section in chunk_dists[n]:
                                chunk_dists[section][n] = chunk_dists[n][section]
                        else:
                            path = _find_path(center, get_center(n), blockmap1)
                            if _is_close(path):
                                chunk_dists[section][n] = path

        sys.stdout.write("\r                                                                  \r")

        if blockmap1.chunkCount() > 10 + chunk_count:
            print("storing chunks...")
            blockmap1.store()
            chunk_count = blockmap1.chunkCount()

    with open("../data/other/connected_chunks.json", "w") as f:
        json.dump({str(k1): {str(k2): list(v2) for k2, v2 in v1.items()} for k1, v1 in chunk_dists.items()}, f,
                  indent=4)


blockmap1 = blockmap.Blockmap(400, -1175, 1500, -180)
blockmap1.load()
calculate_connected_chunks(blockmap1)
