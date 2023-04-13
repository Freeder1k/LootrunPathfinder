import json
from datetime import datetime
from multiprocessing import Lock

import numpy as np

import dist_matrix
import pathing
import tsp
import util
from blockmap import Blockmap


def main():
    # file = input('Input file name:\n')
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        data = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    util.log("===================================================================================================")
    util.log("===================================================================================================")

    util.log("Reading saved blockmap...")
    block_map = Blockmap.init_instance(Lock())
    block_map.load()
    util.log(block_map.chunkCount(), "chunks loaded")

    util.log("Calculating distances...")
    distance_matrix = np.array(dist_matrix.distance_matrix(data))
    unknown_distances = [data[i] for i in range(len(distance_matrix[0])) if distance_matrix[0][i] == 10000000000000000]
    if len(unknown_distances) > 0:
        util.log("Couldn't calculate distances for chests:", unknown_distances)

    util.log("Storing blockmap...")
    block_map.store()

    input("Press enter to continue...")

    permutation = tsp.calculate_best_permutation(distance_matrix)

    input("Press enter to continue...")

    point_data, total_dist = pathing.calculate_path(block_map, data, permutation)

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
