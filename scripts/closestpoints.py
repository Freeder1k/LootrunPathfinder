import math
import operator
import sys
from os import path

sys.path.append(path.dirname(path.dirname(path.abspath(__file__))))
from lootrun_pathfinder import config

# p = [([1153, 124, -273], 3), ([1095, 61, -697], 1), ([490, 106, -307], 3), ([674, 77, -600], 2), ([709, 93, -465], 1), ([732, 101, -390], 3), ([782, 57, -460], 1), ([839, 42, -754], 1), ([1324, 72, -1116], 1)]

# p = [([782, 57, -460], 1),([709, 93, -465], 1),([967, 89, -556], 1),([1095, 62, -697], 1),([1279, 78, -1136], 1),([1324, 72, -1116], 1),([934, 76, -927], 1),([840, 42, -754], 1)]

p = [((959, 96, -1149), 3)]

data = config.TELEPORTS.keys()


# file = "chest_coords.json"
# with open(file, 'r') as f:
#    data = np.array([[c['x'], c['y'], c['z']] for c in json.load(f)['chests']])

def dist(p1, p2):
    (x1, y1, z1) = p1
    (x2, y2, z2) = p2
    return math.hypot(x2 - x1, y2 - y1, z2 - z1)


for i in range(len(p)):
    print(p[i][0], ":")
    for ab in sorted([(dist(p1, p[i][0]), p1) for p1 in data], key=operator.itemgetter(0))[0:p[i][1]]:
        # print(round(ab[0],1), ":", ab[1])
        print(dist(ab[1], p[i][0]), ab[1], config.TELEPORTS[ab[1]])
        # print("        {\n            \"x\":", str(ab[1][0]) + ",")
        # print("            \"y\":", str(ab[1][1]) + ",")
        # print("            \"z\":", str(ab[1][2]) + "\n        },")
