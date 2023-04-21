import json
import multiprocessing as mp
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import astar, config, util, heuristics
from lootrun_pathfinder.blockmap import Blockmap
from lootrun_pathfinder.algorithms import floyd_warshall
from lootrun_pathfinder.point_3d import Point3D

_chunk_count = 0
terminated = False
data_file = "../lootrun_dists.json"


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

    adistmatrix = [[config.UNKNOWN_PATH_COST * 100 for _ in range(2 * n)] for _ in range(2 * n)]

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


def _dist_dict_to_json(dist_dict):
    with open(data_file, "w") as f:
        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()}, f, indent=4)


def _calc_dists(data, i, goals, reverse=False):
    try:
        global terminated
        if not terminated:
            p1 = data[i]
            block_map = Blockmap.get_instance()

            pfinder = astar.AstarTask(p1, False, block_map, task_id=i, backwards_path=reverse)

            util.dlog("Running first A* iteration for chest", i, p1)
            pfinder.run(config.DIST_MATRIX_CHEST_PRIMARY_TIMEOUT, *goals)
            util.dlog("Running second A* iteration for chest", i, p1)
            pfinder.run(config.DIST_MATRIX_CHEST_SECONDARY_TIMEOUT, *goals)

            global _chunk_count
            if block_map.chunkCount() > 100 + _chunk_count:
                block_map.load_and_store()
                _chunk_count = block_map.chunkCount()

            if reverse:
                util.log("Finished calculating reverse distances to chest", i, p1)
            else:
                util.log("Finished calculating distances from chest", i, p1)

            return [pfinder.get_dist(p2) for p2 in data]
        else:
            return None
    except KeyboardInterrupt:
        util.dlog("Shutting down process with PID:", os.getpid())
        terminated = True
        return None


def _get_goals(p1, data, dist_dict, tp_heuristics):
    h_dists = [
        (p2, heuristics.h(p1, p2, teleport_heuristics=tp_heuristics[p2]))
        for p2 in data]
    sorted_dists = sorted(h_dists, key=lambda t: t[1])
    return [p2 for p2, d in
            sorted_dists[0:min(len(sorted_dists), config.DIST_MATRIX_MAX_DIST_CALCULATIONS)]
            if not (p2 in dist_dict[p1])
            or (config.DIST_MATRIX_RECALCULATE_UNKNOWN_DISTS and dist_dict[p1][p2] == -1)]


def _mp_initializer(lock: mp.Lock, barrier: mp.Barrier):
    block_map = Blockmap.init_instance(lock)
    block_map.load()
    global _chunk_count
    _chunk_count = block_map.chunkCount()
    barrier.wait()


def calculate_distance_matrix(chest_data: list[Point3D]) -> list[list[int]]:
    dist_dict = {p: {} for p in chest_data}

    if os.path.exists(data_file):
        with open(data_file, "r") as f:
            dist_dict.update({Point3D.from_str(k1):
                                  {Point3D.from_str(k2): v2 for k2, v2 in v1.items()}
                              for k1, v1 in json.load(f).items()})

    tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, config.TELEPORTS, False) for p in chest_data}

    p_count = max(1, min(config.MULTIPROCESSING_PROCESS_COUNT, os.cpu_count()))
    init_barrier = mp.Barrier(p_count + 1)
    with mp.Pool(processes=p_count,
                 initializer=_mp_initializer,
                 initargs=(Blockmap.get_instance().lock, init_barrier)
                 ) as pool:
        init_barrier.wait()

        util.log("Calculating distances...")

        goals = {p1: _get_goals(p1, chest_data, dist_dict, tp_heuristics) for p1 in chest_data}
        res = {p1: pool.apply_async(_calc_dists, args=(chest_data, i, goals[p1])) for i, p1 in enumerate(chest_data)
               if len(goals[p1]) > 0}

        for i, p1 in enumerate(chest_data):
            if p1 not in res:
                for p2 in chest_data:
                    if p2 not in dist_dict[p1]:
                        dist_dict[p1][p2] = -1
            else:
                dists = res[p1].get()

                for j, p2 in enumerate(chest_data):
                    if p2 not in dist_dict[p1] or dists[j] < dist_dict[p1][p2] or dist_dict[p1][p2] == -1:
                        dist_dict[p1][p2] = dists[j]

                amount = len([d for d in dists if d != -1])
                util.dlog(f"Calculated {amount} distances from chest {i}.")
                if amount > 0:
                    _dist_dict_to_json(dist_dict)

        util.log("Calculating reverse distances...")

        goals = {p1: [p2 for p2 in chest_data if p1 in goals[p2] and dist_dict[p2][p1] == -1] for p1 in chest_data}
        res = {p1: pool.apply_async(_calc_dists, args=(chest_data, i, goals[p1], True)) for i, p1 in enumerate(chest_data)
               if len(goals[p1]) > 0}

        for i, p1 in enumerate(chest_data):
            if p1 in res:
                dists = res[p1].get()

                for j, p2 in enumerate(chest_data):
                    if p1 not in dist_dict[p2] or dists[j] < dist_dict[p2][p1] or dist_dict[p2][p1] == -1:
                        dist_dict[p2][p1] = dists[j]

                amount = len([d for d in dists if d != -1])
                util.dlog(f"Calculated {amount} distances to chest {i}.")
                if amount > 0:
                    _dist_dict_to_json(dist_dict)

    util.log("Storing final distance data...")
    _dist_dict_to_json(dist_dict)

    matrix = floyd_warshall(
        [[dist_dict[p1][p2] if dist_dict[p1][p2] >= 0 else config.UNKNOWN_PATH_COST for p2 in chest_data] for p1 in chest_data])

    util.log("Writing distance matrix to tsp files.")
    _save_as_tsp(matrix)

    return matrix
