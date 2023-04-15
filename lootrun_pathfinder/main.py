import json
import multiprocessing
import os
import sys
from datetime import datetime
from multiprocessing import Lock

import numpy as np

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import dist_matrix, pathing, util, tsp
from lootrun_pathfinder.blockmap import Blockmap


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
    # permutation = [0, 33, 50, 65, 58, 39, 38, 45, 95, 97, 57, 56, 92, 60, 23, 2, 105, 16, 51, 34, 7, 70, 26, 81, 74, 75, 64, 100, 5, 13, 32, 99, 1, 52, 19, 109, 77, 46, 31, 17, 49, 47, 107, 80, 86, 101, 98, 78, 55, 62, 66, 37, 67, 14, 103, 88, 36, 71, 68, 6, 61, 24, 30, 25, 22, 108, 93, 102, 69, 94, 40, 20, 106, 35, 53, 43, 96, 28, 63, 87, 54, 59, 15, 73, 90, 89, 11, 21, 10, 42, 72, 48, 85, 18, 82, 76, 44, 3, 4, 41, 9, 29, 91, 104, 8, 27, 79, 84, 83, 12]

    # input("Press enter to continue...")

    point_data, total_dist = pathing.calculate_path(data, permutation)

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
        from multiprocessing import set_start_method
        set_start_method("spawn")

        main()
    except KeyboardInterrupt:
        print("Shutdown requested...exiting")
        # TODO stop all processes safely
