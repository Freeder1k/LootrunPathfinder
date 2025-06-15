import json
from multiprocessing import Pool

from python_tsp.heuristics import solve_tsp_simulated_annealing, solve_tsp_local_search

from lootrun_pathfinder import util


def _init_worker(distance_matrix1):
    global distance_matrix
    distance_matrix = distance_matrix1


def _simulated_annealing(**kwargs):
    return solve_tsp_simulated_annealing(distance_matrix, **kwargs)


def _local_search(**kwargs):
    return solve_tsp_local_search(distance_matrix, **kwargs)



# TODO keyboardinterrupt multiprocessing stuff here
def solve_tsp(distance_matrix1):
    with Pool(processes=4, initializer=_init_worker, initargs=(distance_matrix1,)) as pool:
        util.log("Calculating first TSP permutation (simulated annealing)...")
        proc_list = []
        for i in range(4):
            proc_list.append(
                pool.apply_async(_simulated_annealing, kwds={"alpha": 0.99, "perturbation_scheme": "ps6"}))
        permutations1 = [p.get() for p in proc_list]
        min1 = min(permutations1, key=lambda t: t[1])
        util.log("Distances:", [t[1] for t in permutations1])
        util.log("Min distance: ", min1[1] / 10)

        util.log("Calculating second TSP permutation (local search)...")
        proc_list = []
        for i in range(8):
            proc_list.append(
                pool.apply_async(_local_search,
                                 kwds={"x0": permutations1[int(i // 2)][0], "perturbation_scheme": "ps4"}))
        permutations2 = [p.get() for p in proc_list]
        min2 = min(permutations2, key=lambda t: t[1])
        util.log("Distances:", [t[1] for t in permutations2])
        util.log("Min distance: ", min2[1] / 10)

        util.log("Calculating third TSP permutation (local search)...")
        proc_list = []
        for i in range(8):
            proc_list.append(
                pool.apply_async(_local_search, kwds={"x0": permutations2[int(i)][0], "perturbation_scheme": "ps2"}))
        permutations3 = [p.get() for p in proc_list]
        min3 = min(permutations3, key=lambda t: t[1])
        util.log("Distances:", [t[1] for t in permutations3])
        util.log("Min distance: ", min3[1] / 10)

        util.log("Calculating fourth TSP permutation (local search)...")
        proc_list = []
        for i in range(8):
            proc_list.append(
                pool.apply_async(_local_search, kwds={"x0": permutations3[i][0], "perturbation_scheme": "ps6"}))
        permutations4 = [p.get() for p in proc_list]
        min4 = min(permutations4, key=lambda t: t[1])
        util.log("Distances:", [t[1] for t in permutations4])
        util.log("Min distance: ", min4[1] / 10)

    permutation, dist = min((min1, min3, min4), key=lambda t: t[1])
    util.log(permutation, dist)

    with open("../permutations.json", "w") as f:
        json.dump(
            {"p1": {int(d): p for p, d in permutations1}, "p2": {int(d): p for p, d in permutations2},
             "p3": {int(d): p for p, d in permutations3}, "p4": {int(d): p for p, d in permutations4}},
            f, indent=4)

    return permutation


def read_sol(file, distmatrix):
    n1 = len(distmatrix)
    permutation = []
    with open(file) as f:
        n2 = int(f.readline()[:-1])
        lines = f.readlines()
        for line in lines:
            permutation = permutation + [int(x) for x in line[:-2].split()]
    if n1 != n2:
        del permutation[1::2]

    len1 = sum([distmatrix[permutation[i]][permutation[i + 1]] for i in range(-1, n1 - 1)])
    len2 = sum([distmatrix[permutation[i]][permutation[i - 1]] for i in range(n1)])
    if len2 < len1:
        permutation.reverse()

    return permutation
