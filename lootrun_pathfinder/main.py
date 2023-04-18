import json
import os
import sys
from datetime import datetime
from multiprocessing import Lock

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import dist_matrix, pathing, util, tsp, config
from lootrun_pathfinder.blockmap import Blockmap
from scripts import path_map


def main():
    # file = input('Input file name:\n')
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    util.log("===================================================================================================")
    util.log("===================================================================================================")

    util.log("Initializing blockmap...")
    Blockmap.init_instance(Lock())
    Blockmap.get_instance().load()

    with Blockmap.get_instance().lock:
        # wait for load to finish
        pass

    util.log("Calculating distance matrix...")
    distance_matrix = np.array(dist_matrix.calculate_distance_matrix(data))
    unknown_distances = [data[i] for i in range(len(data)) if distance_matrix[0][i] == 10000000000000000]
    if len(unknown_distances) > 0:
        util.log("Couldn't calculate distances for chests:", unknown_distances)

    with Blockmap.get_instance().lock:
        # wait for load to finish
        pass

    if config.SOLVE_TSP_EXTERNALLY:
        sol_file = input("Input solution file: ")
        permutation = tsp.read_sol(sol_file, distance_matrix)
    else:
        permutation = tsp.calculate_best_permutation(distance_matrix)

    point_data, total_dist = pathing.calculate_path(data, permutation, distance_matrix)

    lootrun_file = "../lootrun_d" + str(total_dist) + ".json"

    util.log("Saving lootrun file...")
    points = [{"x": point_data[i][0] + 0.5, "y": point_data[i][1] + 0.5, "z": point_data[i][2] + 0.5} for i in
              range(len(point_data)) if point_data[i - 1] != point_data[i]]
    chests = [{"x": int(data[i][0]), "y": int(data[i][1]), "z": int(data[i][2])} for i in permutation]


    note1 = {"location": chests[0],
             "note": "Chest count: " + str(len(chests)) + "\nTotal distance: " + str(total_dist / 10)}
    note2pos = {"x": int(data[0][0]), "y": int(data[0][1]) + 20, "z": int(data[0][2])}
    with open("config.py", "r") as f:
        configtxt = f.read()
    note2 = {"location": note2pos, "note": configtxt}

    with open(lootrun_file, "w") as f:
        json.dump(
            {"points": points, "chests": chests, "notes": [note1, note2],
             "date": datetime.now().strftime('%b %d, %Y %I:%M:%S %p')},
            f, indent=4)

    path_map.draw_path(lootrun_file)

    util.log("Chest count: ", len(data))
    util.log("Total distance: ", total_dist / 10)


if __name__ == "__main__":
    try:
        from multiprocessing import set_start_method

        set_start_method("spawn")

        main()
    except KeyboardInterrupt:
        print("Shutdown requested...exiting")
        # TODO stop all processes safely
