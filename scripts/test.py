import os
import sys
import time
from multiprocessing import Lock

import anvil
import psutil

from os import path

from anvil import Chunk

sys.path.append( path.dirname( path.dirname( path.abspath(__file__) ) ) )
from lootrun_pathfinder import blockmap, config, util

def astar_test():
    blockmap1 = blockmap.Blockmap()

    util.log("Reading saved blockmap...")
    blockmap1.load()
    util.log(blockmap1.chunkCount(), "chunks loaded")

    p1 = (959, 96, -1149)
    p2 = (982, 73, -678)
    p4 = (547, 87, -565)
    p3 = (553, 75, -509)

    util.log("Running A*...")
    # pfinder = fast_astar.AstarTask(p1, True, blockmap1)

    # path = pfinder.run(60, p2)

    # print(pfinder.get_dist(p2))
    # print(path)
    #print(path._single_path(p1, p2, blockmap1, 0))


def blockmap_test():
    blockmap2 = blockmap.Blockmap()

    process = psutil.Process(os.getpid())
    print("Mem:", process.memory_info().rss)  # in bytes
    start = time.time()
    #blockmap1.load()
    end = time.time()
    print("Read time 1:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes

    start = time.time()
    blockmap2.load()
    end = time.time()
    print("Read time 2:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes

    start = time.time()
    #blockmap1.store()
    end = time.time()
    print("Store time 1:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes

    start = time.time()
    blockmap2.store()
    end = time.time()
    print("Store time 2:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes


def blockmap_test2():
    blockmap1 = blockmap.Blockmap()
    #blockmap2 = blockmap_old.Blockmap()
    blockmap1.load()

    #for chunk in blockmap1.chunks:
        #blockmap2.load_chunk(chunk)


def blockmap_test3():
    #blockmap1 = blockmap_old.Blockmap()
    blockmap2 = blockmap.Blockmap()
    #blockmap1.load()
    blockmap2.load()

    start = time.time()
    truec = 0
    falsec = 0
    for x in range(400, 400):
        if blockmap1.isPassable(x, 80, -700):
            truec += 1
        else:
            falsec += 1
    end = time.time()
    print("Run time 1:" + str(end - start) + "s")
    print(truec, falsec)

    start = time.time()
    truec = 0
    falsec = 0
    for x in range(400, 1500):
        if blockmap2.is_passable(x, 80, -700):
            truec += 1
        else:
            falsec += 1
    end = time.time()
    print("Run time 2:" + str(end - start) + "s")
    print(truec, falsec)

def get_block(x,y,z):
    chunk_x, chunk_z = blockmap.chunkPos(x, z)
    chunk_region = blockmap.region_pos(chunk_x, chunk_z)

    try:
        region = anvil.Region.from_file(
            '../data/regions/r.' + str(chunk_region[0]) + '.' + str(chunk_region[1]) + '.mca')
    except FileNotFoundError:
        util.log("Region (" + str(chunk_region[0]) + ", " + str(chunk_region[1]) + ") not found!")
        return None

    rel_pos = blockmap.region_rel_chunk_pos(chunk_x, chunk_z)

    try:
        chunk = Chunk.from_region(region, *rel_pos)
    except anvil.errors.ChunkNotFound:
        sys.stdout.write("\r                                             \r")
        util.log("Chunk (" + str(chunk_x) + ", " + str(chunk_z) + ") not found!")
        return None

    return chunk.get_block(x&15, y, z&15)

def teleporter_test():
    block_map = blockmap.Blockmap(Lock())
    block_map.load()
    for key, val in config.TELEPORTS.items():
        kp = block_map.is_passable(*key)
        vp = block_map.is_passable(*val)
        if not (kp and vp):
            print(key, kp, get_block(*key), ":", val, vp, get_block(*val))


if __name__ == "__main__":
    config.DEBUG = True
    teleporter_test()
