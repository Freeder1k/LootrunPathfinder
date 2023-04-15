import json
import multiprocessing as mp
import os
import sys
import time
from ast import literal_eval as make_tuple

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import fast_astar, config, util, heuristics
from lootrun_pathfinder.blockmap import Blockmap

_chunk_count = 0
terminated = False


def _dist_calc(data, i, goals):
    try:
        global terminated
        if not terminated:
            p1 = data[i]
            block_map = Blockmap.get_instance()

            pfinder = fast_astar.AstarTask(p1, False, block_map, task_id=i)

            util.dlog("Running first A* iteration for chest", i, p1)
            pfinder.run(config.DIST_MATRIX_CHEST_PRIMARY_TIMEOUT, *goals)
            util.dlog("Running second A* iteration for chest", i, p1)
            pfinder.run(config.DIST_MATRIX_CHEST_SECONDARY_TIMEOUT, *goals)

            global _chunk_count
            if block_map.chunkCount() > 100 + _chunk_count:
                util.dlog("Storing", (block_map.chunkCount() - _chunk_count), "chunks...")
                start = time.time()
                block_map.load_and_store()
                end = time.time()
                util.dlog("Store time:" + str(end - start) + "s")
                _chunk_count = block_map.chunkCount()

            return {p2: (pfinder.get_dist(p2), pfinder.is_reversible(p2)) for p2 in data}
        else:
            return None
    except KeyboardInterrupt:
        util.dlog("Shutting down process with PID:", os.getpid())
        terminated = True
        return None


def _dist(d):
    if d >= 0:
        return d
    return 10000000000000000


def floyd_warshall(dist_matrix):
    node_count = len(dist_matrix)
    for k in range(node_count):
        for i in range(node_count):
            for j in range(node_count):
                if dist_matrix[i][j] > dist_matrix[i][k] + dist_matrix[k][j]:
                    dist_matrix[i][j] = dist_matrix[i][k] + dist_matrix[k][j]
    return dist_matrix


def _mp_initializer(lock: mp.Lock, barrier: mp.Barrier):
    block_map = Blockmap.init_instance(lock)
    barrier.wait()
    block_map.load()
    global _chunk_count
    _chunk_count = block_map.chunkCount()


def distance_matrix(data):
    dist_dict = {}

    if os.path.exists("../data/dist_data.json"):
        with open("../data/dist_data.json", "r") as f:
            dist_dict = {make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                         for k1, v1 in json.load(f).items()}

    tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, config.TELEPORTS) for p in data}

    if config.MULTIPROCESSING_PROCESS_COUNT > 1:
        barrier = mp.Barrier(config.MULTIPROCESSING_PROCESS_COUNT)
        with mp.Pool(processes=config.MULTIPROCESSING_PROCESS_COUNT, initializer=_mp_initializer,
                     initargs=(Blockmap.get_instance().lock, barrier)) as pool:
            procs = {}
            for i in range(len(data)):
                p1 = data[i]
                if p1 not in dist_dict:
                    dist_dict[p1] = {}
                norm_dists = [(j, heuristics.h(p1, data[j], teleport_dists=tp_heuristics[data[j]])) for j in
                              range(len(data))]
                sorted_dists = sorted(norm_dists, key=lambda tup: tup[1])
                goals = [data[j] for j, d in
                         sorted_dists[0:min(len(sorted_dists), config.DIST_MAX_PATH_CALCULATIONS)]
                         if not (data[j] in dist_dict[p1])
                         or (config.DIST_MATRIX_RECALCULATE_UNKOWN_PATHS and dist_dict[p1][data[j]] == -1)
                         ]
                if len(goals) > 0:
                    procs[p1] = pool.apply_async(_dist_calc, args=(data, i, goals))
                else:
                    util.log("No distance calculations needed for chest", i, p1)

            for i in range(len(data)):
                p1 = data[i]
                if p1 not in procs:
                    for p2 in data:
                        if p2 not in dist_dict[p1]:
                            dist_dict[p1][p2] = -1
                    continue
                p = procs[p1]

                dists = p.get()
                util.log("Finished calculating distances for chest", i, p1)

                for p2 in data:
                    if p2 not in dists or dists[p2][0] == -1:
                        dist_dict[p1][p2] = -1
                    else:
                        dist_dict[p1][p2] = dists[p2][0]
                        if p2 in dist_dict \
                                and (
                                p1 not in dist_dict[p2] or (
                                dist_dict[p2][p1] > dists[p2][0] or dist_dict[p2][p1] == -1)) \
                                and dists[p2][1]:
                            dist_dict[p2][p1] = dists[p2][0]

                # util.log("Storing distance matrix...")
                if len(dists) > 0:
                    with open("../data/dist_data.json", "w") as f:
                        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()},
                                  f,
                                  indent=4)

    else:
        for i in range(len(data)):
            p1 = data[i]
            if p1 not in dist_dict:
                dist_dict[p1] = {}
            norm_dists = [(j, heuristics.h(p1, data[j], teleport_dists=tp_heuristics[data[j]])) for j in
                          range(len(data))]
            sorted_dists = sorted(norm_dists, key=lambda tup: tup[1])
            goals = [data[j] for j, d in sorted_dists[0:min(len(sorted_dists), config.DIST_MAX_PATH_CALCULATIONS)]
                     if not (data[j] in dist_dict[p1])
                     or (config.DIST_MATRIX_RECALCULATE_UNKOWN_PATHS and dist_dict[p1][data[j]] == -1)
                     ]
            if len(goals) > 0:
                dists = _dist_calc(data, i, goals)
            else:
                util.log("No distance calculations needed for chest", i, p1)
                for p2 in data:
                    if p2 not in dist_dict[p1]:
                        dist_dict[p1][p2] = -1
                continue

            util.log("Finished calculating distances for chest", i, p1)

            for p2 in data:
                if p2 not in dists or dists[p2][0] == -1:
                    dist_dict[p1][p2] = -1
                else:
                    dist_dict[p1][p2] = dists[p2][0]
                    if p2 in dist_dict \
                            and (
                            p1 not in dist_dict[p2] or (dist_dict[p2][p1] > dists[p2][0] or dist_dict[p2][p1] == -1)) \
                            and dists[p2][1]:
                        dist_dict[p2][p1] = dists[p2][0]

            # util.log("Storing distance matrix...")
            if len(dists) > 0:
                with open("../data/dist_data.json", "w") as f:
                    json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()}, f,
                              indent=4)

    util.log("Storing final distance data...")
    with open("../data/dist_data.json", "w") as f:
        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()}, f, indent=4)

    util.log("Calculating final distance matrix...")
    return floyd_warshall([[_dist(dist_dict[p1][p2]) for p2 in data] for p1 in data])
