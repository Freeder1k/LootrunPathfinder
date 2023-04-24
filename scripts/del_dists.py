import json
import os


def main():
    file = "../data/chest_coords.json"
    with open(file, 'r') as f:
        chests = [(int(c['x']), int(c['y']), int(c['z'])) for c in json.load(f)['chests']]

    dist_dict = {p: {} for p in chests}

    data_file = "../lootrun_dists.json"
    if os.path.exists(data_file):
        with open(data_file, "r") as f:
            dist_dict.update({tuple(map(int, k1[1:-1].split(', '))):
                                  {tuple(map(int, k2[1:-1].split(', '))): v2 for k2, v2 in v1.items()}
                              for k1, v1 in json.load(f).items()})

    to_del = [(1291, 235, -810), (1093, 225, -849)]

    for c in to_del:
        dist_dict.pop(c)
        for d in dist_dict.values():
            d.pop(c)

    with open(data_file, "w") as f:
        json.dump({str(k1): {str(k2): v2 for k2, v2 in v1.items()} for k1, v1 in dist_dict.items()}, f, indent=4)

if __name__ == "__main__":
    main()
