import json
import os
import sys
from datetime import datetime
from multiprocessing import Lock

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import distances, pathing, util, tsp, config
from lootrun_pathfinder.blockmap import Blockmap
from lootrun_pathfinder.point_3d import Point3D
from scripts import path_map


def main():
    # file = input('Input file name:\n')
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        chest_coords = [Point3D.from_json(c) for c in json.load(f)['chests']]

    util.log('=' * 100)
    util.log('=' * 100)

    util.log("Initializing blockmap...")
    Blockmap.init_instance(Lock())
    if config.MULTIPROCESSING_PROCESS_COUNT < 2:
        Blockmap.get_instance().load()

    util.log("Calculating distance matrix...")
    dist_matrix = np.array(distances.calculate_distance_matrix(chest_coords))
    unknown_distances = [chest_coords[i] for i in range(len(chest_coords)) if dist_matrix[0][i] == config.UNKNOWN_PATH_COST]
    if len(unknown_distances) > 0:
        util.log("Couldn't calculate distances to chests:", unknown_distances)

    if config.SOLVE_TSP_EXTERNALLY:
        sol_file = input("Input solution file: ")
        permutation = tsp.read_sol(sol_file, dist_matrix)
    else:
        permutation = tsp.solve_tsp(dist_matrix)

    point_data, total_dist = pathing.calculate_path(chest_coords, permutation, dist_matrix)

    lootrun_file = "../lootrun_d" + str(total_dist) + ".json"

    util.log("Saving lootrun file...")
    points = [{"x": point_data[i][0] + 0.5, "y": point_data[i][1] + 0.5, "z": point_data[i][2] + 0.5} for i in
              range(len(point_data)) if point_data[i - 1] != point_data[i]]
    chests = [{"x": int(chest_coords[i][0]), "y": int(chest_coords[i][1]), "z": int(chest_coords[i][2])} for i in permutation]

    note1 = {"location": chests[0],
             "note": "Chest count: " + str(len(chests)) + "\nTotal distance: " + str(total_dist / 10)}
    note2pos = {"x": int(chest_coords[0][0]), "y": int(chest_coords[0][1]) + 20, "z": int(chest_coords[0][2])}
    with open("config.py", "r") as f:
        configtxt = f.read()
    note2 = {"location": note2pos, "note": configtxt}

    with open(lootrun_file, "w") as f:
        json.dump(
            {"points": points, "chests": chests, "notes": [note1, note2],
             "date": datetime.now().strftime('%b %d, %Y %I:%M:%S %p')},
            f, indent=4)

    path_map.draw_path(lootrun_file)

    util.log("Chest count: ", len(chest_coords))
    util.log("Total distance: ", total_dist / 10)


if __name__ == "__main__":
    try:
        from multiprocessing import set_start_method

        set_start_method("spawn")

        main()
    except KeyboardInterrupt:
        print("Shutdown requested...exiting")
        # TODO stop all processes safely
