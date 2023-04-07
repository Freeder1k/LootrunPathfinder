import collections
import json
import os.path

import numpy as np

import util

chests = set()


def asd():
    file = input('Input file name:\n')

    if (os.path.exists("../data/chest_coords.json")):
        with open("../data/chest_coords.json", 'r') as f:
            chests_list = [(c['x'], c['y'], c['z']) for c in json.load(f)['chests']]
            chests.update(chests_list)

    with open(file, 'r') as f:
        new_data = [(c['x'], c['y'], c['z']) for c in json.load(f)['chests']]
        chests.update(new_data)

    data_to_w = [{"x": c[0], "y": c[1], "z": c[2]} for c in chests]
    with open("../data/chest_coords.json", "w") as f:
        json.dump({"chests": data_to_w}, f, indent=4)

    print("chest count: ", len(chests))


def asdfbla():
    with open("../lootrun.json", 'r') as f:
        data = json.load(f)

    points = data["points"]

    points = [{"x": p[0] + 0.5, "y": p[1] + 0.5, "z": p[2] + 0.5} for p in points]
    print(1)
    data["points"] = points
    with open("../lootrun.json", "w") as f:
        json.dump(data, f, indent=4)


class ChestCoords:
    def __init__(self):
        self.chests = []
        if os.path.exists("../data/chest_coords.json"):
            with open("../data/chest_coords.json", 'r') as f:
                self.chests = [(c['x'], c['y'], c['z']) for c in json.load(f)['chests']]

        print(len(self.chests))
        self.chests = [p for p, count in collections.Counter(self.chests).items() if count <= 1]
        print(len(self.chests))

    def write(self):
        data_to_w = [{"x": c[0], "y": c[1], "z": c[2]} for c in self.chests]
        with open("../data/chest_coords.json", "w") as f:
            json.dump({"chests": data_to_w}, f, indent=4)

    def redo_dist_matrix(self):
        dist_matrix1 = np.zeros((len(self.chests), len(self.chests)))

        if os.path.exists("dist_matrix.json"):
            util.log("Reading stored distance matrix...")
            with open("dist_matrix.json", "r") as fp:
                dist_matrix1 = np.array(json.load(fp))

        dist_dict = {}
        for i in range(len(self.chests)):
            dist_dict[str(self.chests[i])] = {str(self.chests[j]): dist_matrix1[i][j] for j in range(len(self.chests))}

        with open("../data/other/dist_data.json", "w") as f:
            json.dump(dist_dict, f, indent=4)


# ccobj = ChestCoords()
# ccobj.redo_dist_matrix()
asdfbla()
