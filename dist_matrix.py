import json
import os
import time
from ast import literal_eval as make_tuple
from multiprocessing import Pool

import config
import fast_astar
import heuristics
import util


def _dist_calc(data, i, blockmap, goals):
    # TODO create a new blockmap instead of copying once that is made thread safe
    p1 = data[i]

    pfinder = fast_astar.AstarTask(p1, True, blockmap, task_id=i)

    util.log("Running first A* iteration for chest", i, p1)
    pfinder.run(config.DIST_MATRIX_CHEST_PRIMARY_TIMEOUT, *goals)
    util.log("Running second A* iteration for chest", i, p1)
    pfinder.run(config.DIST_MATRIX_CHEST_SECONDARY_TIMEOUT, *goals)

    paths = {}
    for p2 in data:
        path = pfinder.get_path(p2)
        if path is not None:
            paths[p2] = path

    # TODO precalculate reversibility since that is the only thing we need paths for
    return {p2: pfinder.get_dist(p2) for p2 in data}, paths


def _dist(p1, p2, d):
    if d >= 0:
        return d
    # return util.astar_dist(p1, p2) * config.DIST_MATRIX_UNKNOWN_PATH_LEN_MUL
    return 10000000000000000


def floyd_warshall(dist_matrix):
    node_count = len(dist_matrix)
    for k in range(node_count):
        for i in range(node_count):
            for j in range(node_count):
                if dist_matrix[i][j] > dist_matrix[i][k] + dist_matrix[k][j]:
                    dist_matrix[i][j] = dist_matrix[i][k] + dist_matrix[k][j]
    return dist_matrix


def distance_matrix(data, blockmap):
    dist_dict = {}

    if os.path.exists("dist_data.json"):
        with open("dist_data.json", "r") as f:
            dist_dict = {make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                         for k1, v1 in json.load(f).items()}

    chunk_count = blockmap.chunkCount()

    tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, config.teleports) for p in data}

    pool = Pool(processes=4)
    procs = {}
    for i in range(len(data)):
        p1 = data[i]
        if p1 not in dist_dict:
            dist_dict[p1] = {}
        norm_dists = [(j, heuristics.h(p1, data[j], teleport_dists=tp_heuristics[data[j]])) for j in range(len(data))]
        sorted_dists = sorted(norm_dists, key=lambda tup: tup[1])
        goals = [data[j] for j, d in sorted_dists[0:min(len(sorted_dists), config.DIST_MAX_PATH_CALCULATIONS)]
                 if not (data[j] in dist_dict[p1])
                 or (config.DIST_MATRIX_RECALCULATE_UNKOWN_PATHS and dist_dict[p1][data[j]] == -1)
                 ]
        if len(goals) > 0:
            procs[p1] = pool.apply_async(_dist_calc, args=(data, i, blockmap, goals))
        else:
            util.log("No distance calculations needed for chest", i, p1)

    pool.close()
    for i in range(len(data)):
        p1 = data[i]
        if p1 not in procs:
            for p2 in data:
                if p2 not in dist_dict[p1]:
                    if p2 in dist_dict and p1 in dist_dict[p2]:
                        dist_dict[p1][p2] = dist_dict[p2][p1]
                    else:
                        dist_dict[p1][p2] = -1
            continue
        p = procs[p1]

        dists, paths = p.get()
        util.log("Finished calculating distances for chest", i, p1)

        for p2 in data:
            if p2 not in dists or dists[p2] == -1:
                dist_dict[p1][p2] = -1
            else:
                dist_dict[p1][p2] = dists[p2]
                if p2 in dist_dict and p2 in paths \
                        and (p1 not in dist_dict[p2] or (dist_dict[p2][p1] > dists[p2] or dist_dict[p2][p1] == -1)) \
                        and fast_astar.is_reversible(paths[p2]):
                    dist_dict[p2][p1] = dists[p2]

        if blockmap.chunkCount() > 10 + chunk_count:
            util.log("Storing", (blockmap.chunkCount() - chunk_count), "chunks...")
            start = time.time()
            blockmap.store()
            end = time.time()
            util.log("Store time:" + str(end - start) + "s")
            chunk_count = blockmap.chunkCount()

        # util.log("Storing distance matrix...")
        if len(dists) > 0:
            with open("dist_data.json", "w") as f:
                json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()}, f,
                          indent=4)

    util.log("Storing final distance data...")
    with open("dist_data.json", "w") as f:
        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()}, f, indent=4)

    util.log("Calculating final distance matrix...")
    return floyd_warshall([[_dist(p1, p2, dist_dict[p1][p2]) for p2 in data] for p1 in data])
