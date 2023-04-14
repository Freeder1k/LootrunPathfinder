import os
import time
from multiprocessing import Pool

import config
import fast_astar
import util
from blockmap import Blockmap

_chunk_count = 0
terminated = False

def _split(start, end, segments):
    if segments == 0:
        return []
    x_delta = (end[0] - start[0]) / float(segments)
    y_delta = (end[1] - start[1]) / float(segments)
    z_delta = (end[2] - start[2]) / float(segments)
    return [(start[0] + i * x_delta, start[1] + i * y_delta, start[2] + i * z_delta) for i in range(segments)]


def _single_path(p1, p2, i):
    try:
        global terminated
        if not terminated:
            path = None
            block_map = Blockmap.get_instance()
            global _chunk_count
            if _chunk_count == 0:
                _chunk_count = block_map.chunkCount()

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

            util.log("Calculated path from chest", i, p1, "to", p2, "dist:", p_len / 10)
            if path is None:
                util.log("Path from chest", i, p1, "to", p2, "is empty!")
                path = []

            if block_map.chunkCount() > 100 + _chunk_count:
                util.log("Storing", (block_map.chunkCount() - _chunk_count), "chunks...")
                start = time.time()
                block_map.load_and_store()
                end = time.time()
                util.log("Store time:" + str(end - start) + "s")
                _chunk_count = block_map.chunkCount()

            return path, p_len
        else:
            return None
    except KeyboardInterrupt:
        util.dlog("Shutting down process with PID:", os.getpid())
        terminated = True
        return None


def calculate_path(data, permutation):
    util.log("Calculating lootrun path...")
    point_data = []
    total_dist = 0

    if config.MULTIPROCESSING_PROCESS_COUNT > 1:
        with Pool(processes=config.MULTIPROCESSING_PROCESS_COUNT, initializer=Blockmap.init_instance,
                    initargs=(Blockmap.get_instance().lock,)) as pool:
            proc_list = []
            for i in range(len(data) - 1):
                proc_list.append(
                    pool.apply_async(_single_path, args=(data[permutation[i]], data[permutation[i + 1]], i)))

            proc_list.append(
                pool.apply_async(_single_path, args=(data[permutation[-1]], data[permutation[0]], len(data) - 1)))

            pool.close()
            pool.join()
            for p in proc_list:
                (path, p_len) = p.get()
                point_data += path
                total_dist += p_len
    else:
        for i in range(len(data) - 1):
            (path, p_len) = _single_path(data[permutation[i]], data[permutation[i + 1]], i)
            point_data += path
            total_dist += p_len

        (path, p_len) = _single_path(data[permutation[-1]], data[permutation[0]], len(data) - 1)
        point_data += path
        total_dist += p_len

    return point_data, total_dist
