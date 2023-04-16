import multiprocessing as mp
import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import config, fast_astar, util
from lootrun_pathfinder.blockmap import Blockmap

_chunk_count = 0
terminated = False


def _split(start, end, segments):
    if segments == 0:
        return []
    x_delta = (end[0] - start[0]) / float(segments)
    y_delta = (end[1] - start[1]) / float(segments)
    z_delta = (end[2] - start[2]) / float(segments)
    return [(start[0] + i * x_delta, start[1] + i * y_delta, start[2] + i * z_delta) for i in range(segments)]


def _single_path(p1, p2, i, j, o_len):
    try:
        global terminated
        if not terminated:
            block_map = Blockmap.get_instance()

            pfinder = fast_astar.AstarTask(p1, True, block_map, task_id=i)
            pfinder.run(config.LOOTRUN_PATH_TIMEOUT, p2)
            path = pfinder.get_path(p2)
            if path is None:
                # Try the other way
                pfinder = fast_astar.AstarTask(p2, True, block_map, task_id=i, backwards_path=True)
                pfinder.run(config.LOOTRUN_PATH_TIMEOUT, p1)
                path = pfinder.get_path(p1)
                if path is None:
                    p_len = util.dist(p1, p2) * 10
                    path = _split(p1, p2, int(p_len // 200))
                    util.dlog("using split for", i, ":", p_len / 10)
                else:
                    p_len = pfinder.get_dist(p1)
                    util.dlog("using reverse for", i, ":", p_len / 10)
            else:
                p_len = pfinder.get_dist(p2)

            util.log("Calculated path from chest", i, p1, "to", j, p2, "dist:", p_len / 10)
            if path is None:
                util.elog("Path from chest", i, p1, "to", j, p2, "is empty!")
                path = []

            global _chunk_count
            if block_map.chunkCount() > 100 + _chunk_count:
                util.dlog("Storing", (block_map.chunkCount() - _chunk_count), "chunks...")
                start = time.time()
                block_map.load_and_store()
                end = time.time()
                util.dlog("Store time:" + str(end - start) + "s")
                _chunk_count = block_map.chunkCount()

            if o_len != p_len:
                util.dlog("Distance from chest", i, p1, "to", j, p2, "is", p_len, "instead of", str(o_len) + ".")

            return path, p_len
        else:
            return None
    except KeyboardInterrupt:
        util.dlog("Shutting down process with PID:", os.getpid())
        terminated = True
        return None


def _mp_initializer(lock: mp.Lock, barrier: mp.Barrier):
    block_map = Blockmap.init_instance(lock)
    barrier.wait()
    block_map.load()
    global _chunk_count
    _chunk_count = block_map.chunkCount()


def calculate_path(data, permutation, dist_data):
    util.log("Calculating lootrun path...")
    point_data = []
    total_dist = 0

    if config.MULTIPROCESSING_PROCESS_COUNT > 1:
        barrier = mp.Barrier(config.MULTIPROCESSING_PROCESS_COUNT)
        with mp.Pool(processes=config.MULTIPROCESSING_PROCESS_COUNT, initializer=_mp_initializer,
                     initargs=(Blockmap.get_instance().lock, barrier)) as pool:
            procs = []
            for i in range(len(data) - 1):
                procs.append(
                    pool.apply_async(_single_path,
                                     args=(data[permutation[i]], data[permutation[i + 1]], permutation[i],
                                           permutation[i + 1], dist_data[permutation[i]][permutation[i + 1]])))

            procs.append(
                pool.apply_async(_single_path,
                                 args=(data[permutation[-1]], data[permutation[0]], permutation[-1],
                                       permutation[0], dist_data[permutation[-1]][permutation[0]])))

            i = 0
            for p in procs:
                (path, p_len) = p.get()
                point_data += path
                total_dist += p_len

            util.elog(permutation[len(data) - 1], permutation[0])
    else:
        for i in range(len(data) - 1):
            (path, p_len) = _single_path(data[permutation[i]], data[permutation[i + 1]], permutation[i],
                                         permutation[i + 1], dist_data[permutation[i]][permutation[i + 1]])
            point_data += path
            total_dist += p_len

        (path, p_len) = _single_path(data[permutation[-1]], data[permutation[0]], permutation[-1],
                                     permutation[0], dist_data[permutation[-1]][permutation[0]])
        point_data += path
        total_dist += p_len

    return point_data, total_dist
