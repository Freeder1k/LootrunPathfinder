import json
import os
import sys
from multiprocessing import Lock

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import blockmap, astar, config


def floyd_warshall_path(dist_matrix):
    n = len(dist_matrix)
    paths = [[[i, j] for j in range(n)] for i in range(n)]
    node_count = len(dist_matrix)
    for k in range(node_count):
        for i in range(node_count):
            for j in range(node_count):
                if dist_matrix[i][j] > dist_matrix[i][k] + dist_matrix[k][j]:
                    dist_matrix[i][j] = dist_matrix[i][k] + dist_matrix[k][j]
                    paths[i][j] = paths[i][k] + paths[k][j]
    return dist_matrix, paths


def main():
    a = 74
    b = 75

    dist_dict = {}
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]
    """
    if os.path.exists("../data/dist_data.json"):
        with open("../data/dist_data.json", "r") as f:
            dist_dict = {make_tuple(k1): {make_tuple(k2): v2 for k2, v2 in v1.items()}
                         for k1, v1 in json.load(f).items()}

    distmatrix, paths = floyd_warshall_path([[dist_matrix._dist(dist_dict[p1][p2]) for p2 in data] for p1 in data])
    """
    block_map = blockmap.Blockmap.init_instance(Lock())
    block_map.load()

    pfinder = astar.AstarTask(data[a], True, block_map)
    pfinder.run(config.LOOTRUN_PATH_TIMEOUT, data[b])
    # path = pfinder.get_path(data[b])
    p_len = pfinder.get_dist(data[b])
    print(p_len)

    pfinder = astar.AstarTask(data[b], True, block_map, backwards_path=True)
    pfinder.run(config.LOOTRUN_PATH_TIMEOUT, data[a])
    # path = pfinder.get_path(data[b])
    p_len = pfinder.get_dist(data[a])
    print(p_len)

    # print(distmatrix[a][b])
    # print(paths[a][b])


if __name__ == "__main__":
    main()
