import json
import os
import sys
from ast import literal_eval as make_tuple

import lootrun_pathfinder.algorithms

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import distances


def dist_data_to_qs():
    dist_dict = {}
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    if os.path.exists("../data/dist_data.json"):
        with open("../data/dist_data.json", "r") as f:
            dist_dict = {make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                         for k1, v1 in json.load(f).items()}

    distmatrix = lootrun_pathfinder.algorithms.floyd_warshall([[dist_matrix._dist(dist_dict[p1][p2]) for p2 in data] for p1 in data])

    with open("../dist_data.qs", 'w') as f:
        n = len(data)
        f.write(str(3 * n) + " " + str(n ** 2 + 2 * n) + "\n")
        for x, y, z in data:
            f.write(str(x) + " " + str(-z) + "\n")
        for x, y, z in data:
            f.write(str(x) + " " + str(-z) + "\n")
        for x, y, z in data:
            f.write(str(x) + " " + str(-z) + "\n")
        for i in range(n):
            f.write(str(i) + " " + str(n + i) + " 0\n")
            f.write(str(n + i) + " " + str(2 * n + i) + " 0\n")
        for i in range(len(data)):
            for j in range(len(data)):
                f.write(str(2 * n + i) + " " + str(j) + " " + str(distmatrix[i][j]) + "\n")


def qs_to_permutation():
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    edges = {}

    with open("../dist_data.qs", 'r') as f:
        print(f.readline())
        for i in range(len(data)):
            f.readline()

        for i in range(len(data)):
            line = f.readline()
            print(line)
            edge = line.split(" ")
            print(edge)
            edges[int(edge[0])] = int(edge[1])

    permutation = [0]

    next_edge = edges[0]
    for i in range(len(data) - 1):
        permutation.append(next_edge)
        next_edge = edges[next_edge]

    print(permutation)


def dist_data_to_tsp():
    dist_dict = {}
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    if os.path.exists("../data/dist_data.json"):
        with open("../data/dist_data.json", "r") as f:
            dist_dict = {make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                         for k1, v1 in json.load(f).items()}

    distmatrix = lootrun_pathfinder.algorithms.floyd_warshall([[dist_matrix._dist(dist_dict[p1][p2]) for p2 in data] for p1 in data])

    with open("../dist_data.tsp", 'w') as f:
        f.write("NAME: pfinder\n")
        f.write("TYPE: TSP\n")
        f.write("COMMENT: asymmetric tsp\n")
        f.write("DIMENSION: " + str(len(data)) + "\n")
        f.write("EDGE_WEIGHT_TYPE: EXPLICIT\n")
        f.write("EDGE_WEIGHT_FORMAT: FULL_MATRIX\n")
        f.write("EDGE_WEIGHT_SECTION\n")
        for dlist in distmatrix:
            f.write(" ".join(str(x) for x in dlist) + "\n")


def dist_data_to_tsp2():
    dist_dict = {}
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    if os.path.exists("../data/dist_data.json"):
        with open("../data/dist_data.json", "r") as f:
            dist_dict = {make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                         for k1, v1 in json.load(f).items()}

    distmatrix = lootrun_pathfinder.algorithms.floyd_warshall([[dist_matrix._dist(dist_dict[p1][p2]) for p2 in data] for p1 in data])

    n = len(data)
    adistmatrix = [[100000000000 for _ in range(3 * n)] for _ in range(3 * n)]

    for i in range(n):
        adistmatrix[i][n + i] = 0
        adistmatrix[n+i][i] = 0
        adistmatrix[n + i][2 * n + i] = 0
        adistmatrix[2 * n + i][n + i] = 0

    for i in range(n):
        for j in range(n):
            adistmatrix[2 * n + i][j] = distmatrix[i][j]
            adistmatrix[j][2 * n + i] = distmatrix[i][j]

    with open("../dist_data.tsp", 'w') as f:
        f.write("NAME: pfinder\n")
        f.write("TYPE: TSP\n")
        f.write("COMMENT: asymmetric tsp\n")
        f.write("DIMENSION: " + str(3 * n) + "\n")
        f.write("EDGE_WEIGHT_TYPE: EXPLICIT\n")
        f.write("EDGE_DATA_FORMAT: EDGE_LIST\n")
        f.write("EDGE_WEIGHT_FORMAT: FULL_MATRIX\n")
        f.write("EDGE_DATA_SECTION\n")
        for i in range(3 * n):
            for j in range(3 * n):
                if adistmatrix[i][j] != 100000000000:
                    f.write(str(i) + " " + str(j) + "\n")
        f.write("-1\n")
        f.write("EDGE_WEIGHT_SECTION\n")
        for dlist in adistmatrix:
            f.write(" ".join(str(x) for x in dlist) + "\n")


def dist_data_to_tsp3():
    dist_dict = {}
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    if os.path.exists("../data/dist_data.json"):
        with open("../data/dist_data.json", "r") as f:
            dist_dict = {make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                         for k1, v1 in json.load(f).items()}

    distmatrix = lootrun_pathfinder.algorithms.floyd_warshall([[dist_matrix._dist(dist_dict[p1][p2]) for p2 in data] for p1 in data])

    n = len(data)
    adistmatrix = [[100000000 for _ in range(2 * n)] for _ in range(2 * n)]

    M = 200000

    for i in range(n):
        adistmatrix[i][n + i] = 0
        adistmatrix[n + i][i] = 0

    for i in range(n):
        for j in range(n):
            adistmatrix[n + i][j] = distmatrix[i][j] + M
            adistmatrix[j][n + i] = distmatrix[i][j] + M

    print(n * M)

    with open("../dist_data.tsp", 'w') as f:
        f.write("NAME: pfinder\n")
        f.write("TYPE: TSP\n")
        f.write("COMMENT: asymmetric tsp\n")
        f.write("DIMENSION: " + str(2 * n) + "\n")
        f.write("EDGE_WEIGHT_TYPE: EXPLICIT\n")
        f.write("EDGE_WEIGHT_FORMAT: FULL_MATRIX\n")
        f.write("EDGE_WEIGHT_SECTION\n")
        for dlist in adistmatrix:
            f.write(" ".join(str(x) for x in dlist) + "\n")


def sol_to_list():
    permutation = []
    with open("../../Concorde/TSP/dist_data.sol") as f:
        f.readline()
        lines = f.readlines()
        for line in lines:
            permutation = permutation + [int(x) for x in line[:-2].split()]
    del permutation[1::2]
    print(len(permutation))
    print(permutation)


if __name__ == "__main__":
    # qs_to_permutation()
    # dist_data_to_qs()
    #dist_data_to_tsp3()
    sol_to_list()
