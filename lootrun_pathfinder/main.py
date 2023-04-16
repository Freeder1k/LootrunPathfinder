import json
import os
import sys
from datetime import datetime
from multiprocessing import Lock

import numpy as np


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import dist_matrix, pathing, util, tsp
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
    distance_matrix = np.array(dist_matrix.distance_matrix(data))
    unknown_distances = [data[i] for i in range(len(data)) if distance_matrix[0][i] == 10000000000000000]
    if len(unknown_distances) > 0:
        util.log("Couldn't calculate distances for chests:", unknown_distances)
    with open("../dist_matrix_dump.json", "w") as f:
        json.dump(
            distance_matrix.tolist(), f, indent=4)

    # input("Press enter to continue...")

    # TODO keyboardinterrupt multiprocessing stuff here
    permutation = tsp.calculate_best_permutation(distance_matrix)
    #permutation = [0, 33, 22, 25, 30, 36, 14, 88, 103, 6, 61, 24, 68, 71, 67, 37, 38, 66, 62, 55, 101, 98, 86, 80, 78, 107, 49, 47, 17, 31, 46, 77, 19, 109, 52, 1, 99, 32, 13, 5, 100, 64, 75, 74, 81, 26, 70, 7, 34, 51, 16, 2, 105, 23, 60, 92, 56, 57, 45, 95, 97, 39, 58, 65, 50, 108, 93, 102, 84, 79, 27, 8, 104, 91, 9, 29, 85, 18, 82, 44, 76, 3, 4, 41, 48, 72, 42, 21, 11, 89, 10, 90, 73, 15, 59, 54, 87, 63, 28, 35, 106, 20, 40, 94, 53, 43, 96, 69, 83, 12]

    # input("Press enter to continue...")

    point_data, total_dist = pathing.calculate_path(data, permutation, distance_matrix)

    lootrun_file = "../lootrun_ed" + str(total_dist) + ".json"

    util.log("Saving lootrun file...")
    points = [{"x": point_data[i][0] + 0.5, "y": point_data[i][1] + 0.5, "z": point_data[i][2] + 0.5} for i in
              range(len(point_data)) if point_data[i - 1] != point_data[i]]
    chests = [{"x": int(data[i][0]), "y": int(data[i][1]), "z": int(data[i][2])} for i in permutation]

    with open(lootrun_file, "w") as f:
        json.dump(
            {"points": points, "chests": chests, "notes": [], "date": datetime.now().strftime('%b %d, %Y %I:%M:%S %p')},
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
