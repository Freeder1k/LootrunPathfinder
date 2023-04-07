import json
from datetime import datetime
from multiprocessing import Pool

import numpy as np
from python_tsp.heuristics import solve_tsp_local_search, solve_tsp_simulated_annealing

import blockmap
import config
import dist_matrix
import fast_astar
import util


def _split(start, end, segments):
    if segments == 0:
        return []
    x_delta = (end[0] - start[0]) / float(segments)
    y_delta = (end[1] - start[1]) / float(segments)
    z_delta = (end[2] - start[2]) / float(segments)
    return [(start[0] + i * x_delta, start[1] + i * y_delta, start[2] + i * z_delta) for i in range(segments)]


def calculate_best_permutation(distance_matrix):
    pool = Pool(processes=4)
    util.log("Calculating first TSP permutation (simulated annealing)...")
    proc_list = []
    for i in range(4):
        proc_list.append(
            pool.apply_async(solve_tsp_simulated_annealing, args=(distance_matrix,),
                             kwds={"alpha": 0.99, "perturbation_scheme": "ps6"}))
    permutations1 = [p.get() for p in proc_list]
    min1 = min(permutations1, key=lambda t: t[1])
    util.log("Distances:", [t[1] for t in permutations1])
    util.log("Min distance: ", min1[1] / 10)

    util.log("Calculating second TSP permutation (local search)...")
    proc_list = []
    for i in range(8):
        proc_list.append(
            pool.apply_async(solve_tsp_local_search, args=(distance_matrix,),
                             kwds={"x0": permutations1[int(i // 2)][0], "perturbation_scheme": "ps4"}))
    permutations2 = [p.get() for p in proc_list]
    min2 = min(permutations2, key=lambda t: t[1])
    util.log("Distances:", [t[1] for t in permutations2])
    util.log("Min distance: ", min2[1] / 10)

    util.log("Calculating third TSP permutation (local search)...")
    proc_list = []
    for i in range(8):
        proc_list.append(
            pool.apply_async(solve_tsp_local_search, args=(distance_matrix,),
                             kwds={"x0": permutations2[int(i)][0], "perturbation_scheme": "ps2"}))
    permutations3 = [p.get() for p in proc_list]
    min3 = min(permutations3, key=lambda t: t[1])
    util.log("Distances:", [t[1] for t in permutations3])
    util.log("Min distance: ", min3[1] / 10)

    util.log("Calculating fourth TSP permutation (local search)...")
    proc_list = []
    for i in range(8):
        proc_list.append(
            pool.apply_async(solve_tsp_local_search, args=(distance_matrix,),
                             kwds={"x0": permutations3[i][0], "perturbation_scheme": "ps6"}))
    permutations4 = [p.get() for p in proc_list]
    min4 = min(permutations4, key=lambda t: t[1])
    util.log("Distances:", [t[1] for t in permutations4])
    util.log("Min distance: ", min4[1] / 10)

    pool.close()
    pool.join()

    permutation, dist = min((min1, min3, min4), key=lambda t: t[1])
    print(permutation, dist)

    with open("../permutations.json", "w") as f:
        json.dump(
            {"p1": {int(d): p for p, d in permutations1}, "p2": {int(d): p for p, d in permutations2},
             "p3": {int(d): p for p, d in permutations3}, "p4": {int(d): p for p, d in permutations4}},
            f, indent=4)

    return permutation


def _get_path(p1, p2, i):
    path = None

    pfinder = fast_astar.AstarTask(p1, True, blockmap.block_map, task_id=i)
    path_dict = pfinder.run(config.LOOTRUN_PATH_TIMEOUT, p2)
    if p2 in path_dict:
        path = path_dict[p2]
    if path is None:
        # Try the other way
        pfinder = fast_astar.AstarTask(p2, True, blockmap.block_map, task_id=i, backwards_path=True)
        path_dict = pfinder.run(config.LOOTRUN_PATH_TIMEOUT, p1)
        if p1 in path_dict:
            path = path_dict[p1]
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
    return path, p_len


def main():
    # file = input('Input file name:\n')
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    util.log("===================================================================================================")
    util.log("===================================================================================================")

    util.log("Reading saved blockmap...")
    block_map = blockmap.Blockmap(400, -1175, 1500, -180)
    block_map.load()
    util.log(block_map.chunkCount(), "chunks loaded")

    util.log("Calculating distances...")
    distance_matrix = np.array(dist_matrix.distance_matrix(data, block_map))

    util.log("Storing blockmap...")
    block_map.store()

    input("Press enter to continue...")
    permutation = calculate_best_permutation(distance_matrix)
    input("Press enter to continue...")

    util.log("Calculating lootrun path...")
    point_data = []
    total_dist = 0
    pool = Pool(processes=4, initializer=blockmap.mp_init_worker,
                initargs=(block_map.minx, block_map.minz, block_map.maxx, block_map.maxz, block_map.lock))
    proc_list = []
    for i in range(len(data) - 1):
        proc_list.append(
            pool.apply_async(_get_path, args=(data[permutation[i]], data[permutation[i + 1]], i)))

    proc_list.append(
        pool.apply_async(_get_path, args=(data[permutation[-1]], data[permutation[0]], len(data) - 1)))

    pool.close()
    pool.join()
    for p in proc_list:
        (path, p_len) = p.get()
        point_data += path
        total_dist += p_len

    util.log("Storing blockmap...")
    block_map.store()

    util.log("Saving lootrun file...")
    points = [{"x": point_data[i][0] + 0.5, "y": point_data[i][1] + 0.5, "z": point_data[i][2] + 0.5} for i in
              range(len(point_data)) if point_data[i - 1] != point_data[i]]
    chests = [{"x": int(data[i][0]), "y": int(data[i][1]), "z": int(data[i][2])} for i in permutation]

    with open("../lootrun.json", "w") as f:
        json.dump(
            {"points": points, "chests": chests, "notes": [], "date": datetime.now().strftime('%b %d, %Y %I:%M:%S %p')},
            f, indent=4)

    util.log("Chest count: ", len(data))
    util.log("Total distance: ", total_dist / 10)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Shutdown requested...exiting")
        # TODO stop all processes safely
