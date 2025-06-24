import json
import os
import sys
from datetime import datetime
from multiprocessing import Lock

import numpy as np

from lootrun_pathfinder.graph_csr import GraphCSR

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import distances, pathing, util, tsp, config, block_manager
from lootrun_pathfinder.point_3d import Point3D
from scripts import path_map
from lootrun_pathfinder import tsp_ortools


def main():
    # file = input('Input file name:\n')
    file = "data/chest_coords.json"
    with open(file, 'r') as f:
        chests = [Point3D.from_json(c) for c in json.load(f)['chests']]


    util.log('=' * 100)
    util.log('=' * 100)

    util.log("Initializing block manager...")
    block_manager.lock = Lock()

    chests = [chest for chest in chests if block_manager.is_passable(chest)]
    print(len(chests))
    # print min and max x and z coordinates of chests
    util.log("Chest coordinates:")
    x_min = min(c.x for c in chests)
    x_max = max(c.x for c in chests)
    z_min = min(c.z for c in chests)
    z_max = max(c.z for c in chests)
    util.log("Min x:", x_min, "Max x:", x_max)
    util.log("Min z:", z_min, "Max z:", z_max)

    util.log("Initializing graph...")

    x_min = ((x_min - 50) >> 4) << 4
    x_max = (((x_max + 50) + 15) >> 4) << 4
    z_min = ((z_min - 50) >> 4) << 4
    z_max = (((z_max + 50) + 15) >> 4) << 4
    print(x_min, z_min)
    graph = GraphCSR(x_min, x_max, z_min, z_max, config.TELEPORTS)#, graph="data/graph.npz")

    util.log("Calculating distance matrix...")
    dist_matrix, paths = graph.pairwise_shortest_paths(chests)

    unknown_distances = [i for i in range(len(chests)) if dist_matrix[0][i] == 16960]
    if len(unknown_distances) > 0:
        util.log("Couldn't calculate distances to chests:", [chests[i] for i in unknown_distances])
        # Remove them from the list of chests and the distance matrix
        chests = [chests[i] for i in range(len(chests)) if i not in unknown_distances]
        dist_matrix = [[dist_matrix[i][j]
                        for j in range(len(chests)) if j not in unknown_distances]
                       for i in range(len(chests)) if i not in unknown_distances]

    # if config.SOLVE_TSP_EXTERNALLY:
    #     sol_file = input("Input solution file: ")
    #     permutation = tsp.read_sol(sol_file, dist_matrix)
    # else:
    #     permutation = tsp.solve_tsp(np.array(dist_matrix))
    permutation = tsp_ortools.solve_tsp(dist_matrix)
    permutation = [chests[i] for i in permutation]
    print("Permutation:", permutation)

    util.log("Calculating lootrun path...")
    point_data, total_dist = pathing.calculate_path2(chests, permutation, paths)

    lootrun_file = f"lootrun_d{total_dist}.json"

    util.log("Saving lootrun file...")
    points_json = [{k: v + 0.5 for k, v in point_data[i].to_json().items()} for i in
              range(len(point_data)) if point_data[i - 1] != point_data[i]]
    chests_json = [c.to_json() for c in chests]

    note1 = {"location": chests[0].to_json(),
             "note": f"Chest count: {len(chests)}\nTotal distance: {total_dist / 10}"}
    with open("lootrun_pathfinder/config.py", "r") as f:
        configtxt = f.read()
    note2 = {"location": chests[0].transposed(dy=20).to_json(), "note": configtxt}

    with open(lootrun_file, "w") as f:
        json.dump(
            {"points": points_json, "chests": chests_json, "notes": [note1, note2],
             "date": datetime.now().strftime('%b %d, %Y %I:%M:%S %p')},
            f, indent=4)

    path_map.draw_path(lootrun_file)

    util.log("Chest count: ", len(chests))
    util.log("Total distance: ", total_dist / 10)


if __name__ == "__main__":
    try:
        from multiprocessing import set_start_method

        set_start_method("spawn")

        main()
    except KeyboardInterrupt:
        print("Shutdown requested...exiting")
        # TODO stop all processes safely
