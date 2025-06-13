import json
import multiprocessing as mp
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import astar, config, util, heuristics, block_manager, algorithms, bidirectional_astar
from lootrun_pathfinder.blockmap import Blockmap
from lootrun_pathfinder.point_3d import Point3D

terminated = False
data_file = "../lootrun_dists.json"
g_tp_heuristics = {}
g_reverse_tp_heuristics = {}
g_chests = []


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


def _calc_dists(i, goals, reverse=False):
    if reverse:
        raise TypeError("Not running reverse with bidirectional astar")
    try:
        global terminated
        if not terminated:
            p1 = g_chests[i]
            # block_map = Blockmap({v: k for k, v in config.TELEPORTS.items()}, g_reverse_tp_heuristics, reverse) \
            #     if reverse else Blockmap(config.TELEPORTS, g_tp_heuristics)

            # pfinder = astar.AstarTask(p1, block_map, False, task_id=i)
            pfinder = bidirectional_astar.BidirectionalAStarTask(
                p1,
                Blockmap(config.TELEPORTS, g_tp_heuristics),
                Blockmap({v: k for k, v in config.TELEPORTS.items()}, g_reverse_tp_heuristics, reverse),
                False,
                task_id=i
            )

            util.dlog("Running first A* iteration for chest", i, p1)
            pfinder.run(config.DIST_MATRIX_CHEST_PRIMARY_TIMEOUT, *goals)
            util.dlog("Running second A* iteration for chest", i, p1)
            pfinder.run(config.DIST_MATRIX_CHEST_SECONDARY_TIMEOUT, *goals)

            if reverse:
                util.log("Finished calculating reverse distances to chest", i, p1)
            else:
                util.log("Finished calculating distances from chest", i, p1)

            return [pfinder.get_dist(p2) for p2 in g_chests]
        else:
            return None
    except KeyboardInterrupt:
        util.dlog("Shutting down process with PID:", os.getpid())
        terminated = True
        return None


def _get_goals(p1, chests, dist_dict, tp_heuristics, recalculate, reverse):
    h_dists = [
        (p2, heuristics.h(p1, p2, teleport_heuristics=tp_heuristics[p2], reverse=reverse))
        for p2 in chests]
    sorted_dists = sorted(h_dists, key=lambda t: t[1])
    return [p2 for p2, d in
            sorted_dists[0:min(len(sorted_dists), config.DIST_MATRIX_MAX_DIST_CALCULATIONS)]
            if ((not reverse) and (p2 not in dist_dict[p1])) or (reverse and (p1 not in dist_dict[p2]))
            or (recalculate and (((not reverse) and dist_dict[p1][p2] == -1) or (reverse and dist_dict[p2][p1] == -1)))]


def _mp_initializer(lock: mp.Lock, barrier: mp.Barrier, chests: list[Point3D]):
    block_manager.lock = lock
    block_manager.load()
    util.dlog(f"Loaded {block_manager.chunk_count()} chunks.")
    global g_tp_heuristics, g_reverse_tp_heuristics
    g_tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, config.TELEPORTS, False) for p in chests}
    reverse_teleports = {v: k for k, v in config.TELEPORTS.items()}
    g_reverse_tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, reverse_teleports, True) for p in
                               chests}
    global g_chests
    g_chests = chests
    barrier.wait()


def calculate_distance_matrix(chests: list[Point3D]) -> list[list[int]]:
    """
    Calculates a distance matrix for the chests in chest_data. This is done by first calculating the distances to the
    closest `config.DIST_MATRIX_MAX_DIST_CALCULATIONS` chests, then calculating the reverse distance for each chest
    that it didn't find the distance for and finally running ford fulkerson on that result to get an estimate for the
    rest of the distances.
    This function also saves the calculated distances in a dictionary format to `data_file` and creates a tsp file
    for the asymmetric tsp and one where it is converted to a symmetric tsp.
    Parameters
    ----------
    chests
        The chests to calculate the distances for.
    Returns
    -------
    list[list[int]]
        A matrix A of size NxN where N = len(chest_data) and A[i][j] corresponds to the distance of chest_data[i] to
        chest_data[j]
    """
    dist_dict = {p: {} for p in chests}

    if os.path.exists(data_file):
        with open(data_file, "r") as f:
            dist_dict.update({Point3D.from_str(k1):
                                  {Point3D.from_str(k2): v2 for k2, v2 in v1.items()}
                              for k1, v1 in json.load(f).items()})

    p_count = max(1, min(config.MULTIPROCESSING_PROCESS_COUNT, os.cpu_count()))
    init_barrier = mp.Barrier(p_count + 1)
    with mp.Pool(processes=p_count,
                 initializer=_mp_initializer,
                 initargs=(block_manager.lock, init_barrier, chests)
                 ) as pool:
        init_barrier.wait()

        util.log("Calculating distances...")

        tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, config.TELEPORTS, False) for p in chests}
        goals = {
            p1: _get_goals(p1, chests, dist_dict, tp_heuristics, config.DIST_MATRIX_RECALCULATE_UNKNOWN_DISTS, False)
            for p1 in chests}
        res = {p1: pool.apply_async(_calc_dists, args=(i, goals[p1])) for i, p1 in enumerate(chests)
               if len(goals[p1]) > 0}

        for i, p1 in enumerate(chests):
            if p1 in res:
                dists = res[p1].get()

                for j, p2 in enumerate(chests):
                    if (dists[j] != -1) and (
                            p2 not in dist_dict[p1] or dists[j] < dist_dict[p1][p2] or dist_dict[p1][p2] == -1):
                        dist_dict[p1][p2] = dists[j]

                amount = len([d for d in dists if d != -1])
                util.dlog(f"Calculated {amount} distances from chest {i}.")
                if amount > 0:
                    _dist_dict_to_json(dist_dict)

        """
        util.log("Calculating reverse distances...")

        reverse_teleports = {v: k for k, v in config.TELEPORTS.items()}
        reverse_tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, reverse_teleports, True) for p in
                                 chests}
        goals = {p1: _get_goals(p1, chests, dist_dict, reverse_tp_heuristics,
                                config.DIST_MATRIX_RECALCULATE_UNKNOWN_REVERSE_DISTS, True) for p1 in chests}
        res = {p1: pool.apply_async(_calc_dists, args=(i, goals[p1], True)) for i, p1 in
               enumerate(chests)
               if len(goals[p1]) > 0}

        for i, p1 in enumerate(chests):
            if p1 in res:
                dists = res[p1].get()

                for j, p2 in enumerate(chests):
                    if (dists[j] != -1) and (
                            p1 not in dist_dict[p2] or dists[j] < dist_dict[p2][p1] or dist_dict[p2][p1] == -1):
                        dist_dict[p2][p1] = dists[j]

                amount = len([d for d in dists if d != -1])
                util.dlog(f"Calculated {amount} distances to chest {i}.")
                if amount > 0:
                    _dist_dict_to_json(dist_dict)
        """

    for p1 in chests:
        for p2 in chests:
            if p2 not in dist_dict[p1]:
                dist_dict[p1][p2] = -1

    util.log("Storing final distance data...")
    _dist_dict_to_json(dist_dict)

    matrix = algorithms.floyd_warshall(
        [[dist_dict[p1][p2] if dist_dict[p1][p2] >= 0 else config.UNKNOWN_PATH_COST for p2 in chests] for p1 in
         chests])
    """
    for i, p in new_paths.items():
        for j, k in p.items():
            util.dlog(f"Found shorter path for chest {chests[i]} for {chests[j]} through chest {chests[k]}")"""

    util.log("Writing distance matrix to tsp files.")
    _save_as_tsp(matrix)

    return matrix



def calculate_distance_matrix2(chests: list[Point3D]) -> list[list[int]]:
    """
    Calculates a distance matrix for the chests in chest_data. This is done by first calculating the distances to the
    closest `config.DIST_MATRIX_MAX_DIST_CALCULATIONS` chests, then calculating the reverse distance for each chest
    that it didn't find the distance for and finally running ford fulkerson on that result to get an estimate for the
    rest of the distances.
    This function also saves the calculated distances in a dictionary format to `data_file` and creates a tsp file
    for the asymmetric tsp and one where it is converted to a symmetric tsp.
    Parameters
    ----------
    chests
        The chests to calculate the distances for.
    Returns
    -------
    list[list[int]]
        A matrix A of size NxN where N = len(chest_data) and A[i][j] corresponds to the distance of chest_data[i] to
        chest_data[j]
    """
    dist_dict = {p: {} for p in chests}

    if os.path.exists(data_file):
        with open(data_file, "r") as f:
            dist_dict.update({Point3D.from_str(k1):
                                  {Point3D.from_str(k2): v2 for k2, v2 in v1.items()}
                              for k1, v1 in json.load(f).items()})

    p_count = max(1, min(config.MULTIPROCESSING_PROCESS_COUNT, os.cpu_count()))
    init_barrier = mp.Barrier(p_count + 1)
    with mp.Pool(processes=p_count,
                 initializer=_mp_initializer,
                 initargs=(block_manager.lock, init_barrier, chests)
                 ) as pool:
        init_barrier.wait()

        util.log("Calculating distances...")

        tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, config.TELEPORTS, False) for p in chests}
        goals = {
            p1: _get_goals(p1, chests, dist_dict, tp_heuristics, config.DIST_MATRIX_RECALCULATE_UNKNOWN_DISTS, False)
            for p1 in chests}
        res = {p1: pool.apply_async(_calc_dists, args=(i, goals[p1])) for i, p1 in enumerate(chests)
               if len(goals[p1]) > 0}

        for i, p1 in enumerate(chests):
            if p1 in res:
                dists = res[p1].get()

                for j, p2 in enumerate(chests):
                    if (dists[j] != -1) and (
                            p2 not in dist_dict[p1] or dists[j] < dist_dict[p1][p2] or dist_dict[p1][p2] == -1):
                        dist_dict[p1][p2] = dists[j]

                amount = len([d for d in dists if d != -1])
                util.dlog(f"Calculated {amount} distances from chest {i}.")
                if amount > 0:
                    _dist_dict_to_json(dist_dict)

        """
        util.log("Calculating reverse distances...")

        reverse_teleports = {v: k for k, v in config.TELEPORTS.items()}
        reverse_tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, reverse_teleports, True) for p in
                                 chests}
        goals = {p1: _get_goals(p1, chests, dist_dict, reverse_tp_heuristics,
                                config.DIST_MATRIX_RECALCULATE_UNKNOWN_REVERSE_DISTS, True) for p1 in chests}
        res = {p1: pool.apply_async(_calc_dists, args=(i, goals[p1], True)) for i, p1 in
               enumerate(chests)
               if len(goals[p1]) > 0}

        for i, p1 in enumerate(chests):
            if p1 in res:
                dists = res[p1].get()

                for j, p2 in enumerate(chests):
                    if (dists[j] != -1) and (
                            p1 not in dist_dict[p2] or dists[j] < dist_dict[p2][p1] or dist_dict[p2][p1] == -1):
                        dist_dict[p2][p1] = dists[j]

                amount = len([d for d in dists if d != -1])
                util.dlog(f"Calculated {amount} distances to chest {i}.")
                if amount > 0:
                    _dist_dict_to_json(dist_dict)
        """

    for p1 in chests:
        for p2 in chests:
            if p2 not in dist_dict[p1]:
                dist_dict[p1][p2] = -1

    util.log("Storing final distance data...")
    _dist_dict_to_json(dist_dict)

    matrix = algorithms.floyd_warshall(
        [[dist_dict[p1][p2] if dist_dict[p1][p2] >= 0 else config.UNKNOWN_PATH_COST for p2 in chests] for p1 in
         chests])
    """
    for i, p in new_paths.items():
        for j, k in p.items():
            util.dlog(f"Found shorter path for chest {chests[i]} for {chests[j]} through chest {chests[k]}")"""

    util.log("Writing distance matrix to tsp files.")
    _save_as_tsp(matrix)

    return matrix
