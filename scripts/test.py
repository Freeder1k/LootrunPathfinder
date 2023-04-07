import os
import time

import psutil

import blockmap
import blockmap_old
import config
import path
import util


def astar_test():
    blockmap1 = blockmap.Blockmap(400, -1175, 1500, -180)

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
    print(path._single_path(p1, p2, blockmap1, 0))


def blockmap_test():
    blockmap1 = blockmap_old.Blockmap(400, -1175, 1500, -180)
    blockmap2 = blockmap.Blockmap(400, -1175, 1500, -180)

    process = psutil.Process(os.getpid())
    print("Mem:", process.memory_info().rss)  # in bytes
    start = time.time()
    blockmap1.load()
    end = time.time()
    print("Read time 1:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes

    start = time.time()
    blockmap2.load()
    end = time.time()
    print("Read time 2:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes

    start = time.time()
    blockmap1.store()
    end = time.time()
    print("Store time 1:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes

    start = time.time()
    blockmap2.store()
    end = time.time()
    print("Store time 2:" + str(end - start) + "s")
    print("Mem:", process.memory_info().rss)  # in bytes


def blockmap_test2():
    blockmap1 = blockmap.Blockmap(400, -1175, 1500, -180)
    blockmap2 = blockmap_old.Blockmap(400, -1175, 1500, -180)
    blockmap1.load()

    for chunk in blockmap1.chunks:
        blockmap2.load_chunk(chunk)


def blockmap_test3():
    blockmap1 = blockmap_old.Blockmap(400, -1175, 1500, -180)
    blockmap2 = blockmap.Blockmap(400, -1175, 1500, -180)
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


if __name__ == "__main__":
    config.DEBUG = True
    blockmap_test3()
