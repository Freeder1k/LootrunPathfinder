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
from lootrun_pathfinder.tsp import solve_tsp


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
    util.log("Chest count:", len(chests))
    x_min = min(c.x for c in chests)
    x_max = max(c.x for c in chests)
    z_min = min(c.z for c in chests)
    z_max = max(c.z for c in chests)

    util.log("Initializing graph...")

    x_min = ((x_min - 50) >> 4) << 4
    x_max = (((x_max + 50) + 15) >> 4) << 4
    z_min = ((z_min - 50) >> 4) << 4
    z_max = (((z_max + 50) + 15) >> 4) << 4
    util.log(f"Min x: {x_min}, Max x: {x_max}")
    util.log(f"Min z: {z_min}, Max z: {z_max}")

    graph = GraphCSR(x_min, x_max, z_min, z_max, config.TELEPORTS)

    util.log("Calculating distance matrix...")
    dist_matrix, paths = graph.pairwise_shortest_paths(chests)
    del graph

    unknown_distances = [i for i in range(len(chests)) if dist_matrix[0][i] >= config.UNKNOWN_PATH_COST]
    if len(unknown_distances) > 0:
        util.log("Couldn't calculate distances to chests:", [chests[i] for i in unknown_distances])
        # Remove them from the list of chests and the distance matrix
        chests = [chests[i] for i in range(len(chests)) if i not in unknown_distances]
        dist_matrix = np.delete(dist_matrix, unknown_distances, axis=0)
        dist_matrix = np.delete(dist_matrix, unknown_distances, axis=1)

    util.log("Writing distance matrix to tsp files.")
    distances.save_as_tsp(dist_matrix)

    permutation = solve_tsp(dist_matrix)
    permutation = [chests[i] for i in permutation]

    util.log("Calculating lootrun path...")
    point_data, total_dist = pathing.calculate_path2(chests, permutation, paths)

    lootrun_file = f"lootrun_d.json"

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


def tsp_test():
    tsp_file = 'lootrun_asym.tsp'
    with open(tsp_file, 'r') as f:
        lines = f.readlines()

    matrix_lines = lines[7:]  # Start from line 8 (index 7)
    dist_matrix = []
    for line in matrix_lines:
        line = line.strip()
        if line == "EOF" or not line:
            break
        row = list(map(float, line.split()))
        dist_matrix.append(row)


    unknown_distances = [i for i in range(len(dist_matrix)) if dist_matrix[0][i] >= config.UNKNOWN_PATH_COST]
    dist_matrix = [[int(dist_matrix[i][j])
                    for j in range(len(dist_matrix)) if j not in unknown_distances]
                   for i in range(len(dist_matrix)) if i not in unknown_distances]

    dist_matrix = np.array(dist_matrix, dtype=np.int_)

    tsp.solve_tsp(dist_matrix)

if __name__ == "__main__":
    try:
        from multiprocessing import set_start_method

        set_start_method("spawn")

        tsp_test()
    except KeyboardInterrupt:
        print("Shutdown requested...exiting")
        # TODO stop all processes safely
