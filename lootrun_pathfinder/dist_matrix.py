import json
import multiprocessing as mp
import os
import sys
import time
from ast import literal_eval as make_tuple

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import astar, config, util, heuristics
from lootrun_pathfinder.blockmap import Blockmap

_chunk_count = 0
terminated = False


def floyd_warshall(dist_matrix):
    node_count = len(dist_matrix)
    for k in range(node_count):
        for i in range(node_count):
            for j in range(node_count):
                if dist_matrix[i][j] > dist_matrix[i][k] + dist_matrix[k][j]:
                    dist_matrix[i][j] = dist_matrix[i][k] + dist_matrix[k][j]
    return dist_matrix


def _calc_dists(data, i, goals, backwards=False):
    try:
        global terminated
        if not terminated:
            p1 = data[i]
            block_map = Blockmap.get_instance()

            pfinder = astar.AstarTask(p1, False, block_map, task_id=i, backwards_path=backwards)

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

            if backwards:
                util.log("Finished calculating backwards distances to chest", i, p1)
            else:
                util.log("Finished calculating distances for chest", i, p1)

            return [pfinder.get_dist(p2) for p2 in data]
        else:
            return None
    except KeyboardInterrupt:
        util.dlog("Shutting down process with PID:", os.getpid())
        terminated = True
        return None


def _mp_initializer(lock: mp.Lock, barrier: mp.Barrier):
    block_map = Blockmap.init_instance(lock)
    block_map.load()
    barrier.wait()
    global _chunk_count
    _chunk_count = block_map.chunkCount()


def _get_goals(p1, data, tp_heuristics, dist_dict):
    h_dists = [(p2, heuristics.h(p1, p2, teleport_dists=tp_heuristics[p2])) for p2 in data]
    sorted_dists = sorted(h_dists, key=lambda tup: tup[1])
    return [p2 for p2, d in
            sorted_dists[0:min(len(sorted_dists), config.DIST_MATRIX_MAX_DIST_CALCULATIONS)]
            if not (p2 in dist_dict[p1])
            or (config.DIST_MATRIX_RECALCULATE_UNKNOWN_DISTS and dist_dict[p1][p2] == -1)]


def _save_as_tsp(distance_matrix):
    n = len(distance_matrix)

    with open("../lootrun_asym.tsp", 'w') as f:
        f.write("NAME: lootrun_asym\n")
        f.write("TYPE: ATSP\n")
        f.write("COMMENT: asymmetric tsp\n")
        f.write("DIMENSION: " + str(n) + "\n")
        f.write("EDGE_WEIGHT_TYPE: EXPLICIT\n")
        f.write("EDGE_WEIGHT_FORMAT: FULL_MATRIX\n")
        f.write("EDGE_WEIGHT_SECTION\n")
        for dlist in distance_matrix:
            f.write(" ".join(str(x) for x in dlist) + "\n")

    adistmatrix = [[1000000 for _ in range(2 * n)] for _ in range(2 * n)]

    for i in range(n):
        adistmatrix[i][n + i] = 0
        adistmatrix[n + i][i] = 0
        for j in range(n):
            adistmatrix[n + i][j] = distance_matrix[i][j]
            adistmatrix[j][n + i] = distance_matrix[i][j]

    with open("../lootrun_sym.tsp", 'w') as f:
        f.write("NAME: lootrun_sym\n")
        f.write("TYPE: TSP\n")
        f.write("COMMENT: symmetric tsp using dummy nodes\n")
        f.write("DIMENSION: " + str(2 * n) + "\n")
        f.write("EDGE_WEIGHT_TYPE: EXPLICIT\n")
        f.write("EDGE_WEIGHT_FORMAT: FULL_MATRIX\n")
        f.write("EDGE_WEIGHT_SECTION\n")
        for dlist in adistmatrix:
            f.write(" ".join(str(x) for x in dlist) + "\n")


def calculate_distance_matrix(data):
    data_file = "../lootrun_dists.json"

    dist_dict = {p: {} for p in data}

    if os.path.exists(data_file):
        with open(data_file, "r") as f:
            dist_dict.update({make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                              for k1, v1 in json.load(f).items()})

    tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, False, config.TELEPORTS) for p in data}

    init_barrier = mp.Barrier(config.MULTIPROCESSING_PROCESS_COUNT + 1)
    p_count = max(1, min(config.MULTIPROCESSING_PROCESS_COUNT, os.cpu_count()))
    with mp.Pool(processes=p_count, initializer=_mp_initializer,
                 initargs=(Blockmap.get_instance().lock, init_barrier)) as pool:
        init_barrier.wait()

        res = {}
        all_goals = {}
        for i, p1 in enumerate(data):
            goals = _get_goals(p1, data, tp_heuristics, dist_dict)
            all_goals[p1] = goals
            if len(goals) > 0:
                res[p1] = pool.apply_async(_calc_dists, args=(data, i, goals))
            else:
                util.dlog("No distance calculations needed for chest", i, p1)

        for i, p1 in enumerate(data):
            if p1 not in res:
                for p2 in data:
                    if p2 not in dist_dict[p1]:
                        dist_dict[p1][p2] = -1
            else:
                dists = res[p1].get()

                for j, p2 in enumerate(data):
                    if p2 not in dist_dict[p1] or dists[j] < dist_dict[p1][p2] or dist_dict[p1][p2] == -1:
                        dist_dict[p1][p2] = dists[j]

                if len([d for d in dists if d != -1]) > 0:
                    with open(data_file, "w") as f:
                        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()},
                                  f, indent=4)

        util.log("Calculating backwards distances.")

        res = {}
        for i, p1 in enumerate(data):
            goals = [p2 for p2 in data if p1 in all_goals[p2]]
            goals = goals[0:min(len(goals), config.DIST_MATRIX_MAX_BACKWARDS_DIST_CALCULATIONS)]
            if len(goals) > 0:
                res[p1] = pool.apply_async(_calc_dists, args=(data, i, goals, True))
            else:
                util.dlog("No backwards distance calculations needed for chest", i, p1)

        for i, p1 in enumerate(data):
            if p1 in res:
                dists = res[p1].get()

                for j, p2 in enumerate(data):
                    if p1 not in dist_dict[p2] or dists[j] < dist_dict[p2][p1] or dist_dict[p2][p1] == -1:
                        dist_dict[p2][p1] = dists[j]

                if len([d for d in dists if d != -1]) > 0:
                    with open(data_file, "w") as f:
                        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()},
                                  f, indent=4)

    util.log("Storing final distance data...")
    with open(data_file, "w") as f:
        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()}, f, indent=4)

    util.log("Calculating final distance matrix...")
    matrix = floyd_warshall(
        [[dist_dict[p1][p2] if dist_dict[p1][p2] >= 0 else 100000 for p2 in data] for p1 in data])

    _save_as_tsp(matrix)
    util.log("Distance matrix written to tsp files.")

    return matrix
