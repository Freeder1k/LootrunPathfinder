import json

import cv2
from matplotlib.colors import LinearSegmentedColormap

CHEST_COLOR = (255, 255, 255)  # (b, g, r)
PATH_COLOR_LOW = "red"
PATH_COLOR_HIGH = "yellow"

# DO NOT CHANGE THESE
W = 4034
H = 6414
OFFSET_X = 2383
OFFSET_Z = 6573


def min_max(points):
    min_x, min_y, min_z = points[0]
    max_x, max_y, max_z = points[0]
    for x, y, z in points:
        min_x = min(min_x, x)
        min_y = min(min_y, y)
        min_z = min(min_z, z)
        max_x = max(max_x, x)
        max_y = max(max_y, y)
        max_z = max(max_z, z)

    return (min_x, min_y, min_z), (max_x, max_y, max_z)


def draw_path(lootrun_file: str):
    with open(lootrun_file, 'r') as f:
        data = json.load(f)
        chests = [(int(c['x']), int(c['y']), int(c['z'])) for c in data["chests"]]
        points = [(int(p['x']), int(p['y']), int(p['z'])) for p in data["points"]]

    min_p, max_p = min_max(points + chests)
    diff = max_p[1] - min_p[1] + 1

    cmap = LinearSegmentedColormap.from_list('rg', [PATH_COLOR_LOW, PATH_COLOR_HIGH], N=diff)
    colors = [tuple((int(c[2] * 255), int(c[1] * 255), int(c[0] * 255))) for c in [cmap(i / diff) for i in range(diff)]]

    im = cv2.imread('../data/main-map.png')

    c_count = len(points)

    for i in range(len(points) - 1):
        x1, y1, z1 = points[i]
        x2, y2, z2 = points[i + 1]
        im = cv2.line(im, (x1 + OFFSET_X, z1 + OFFSET_Z), (x2 + OFFSET_X, z2 + OFFSET_Z), convert_blue(colors[y1 - min_p[1]], ((i+1)/c_count)), 2,
                      lineType=cv2.LINE_AA)

    for x, y, z in chests:
        im = cv2.circle(im, (x + OFFSET_X, z + OFFSET_Z), 3, CHEST_COLOR, -1, lineType=cv2.LINE_AA)

    im = im[max(0, min_p[2] + OFFSET_Z - 100): min(H, max_p[2] + OFFSET_Z + 100),
         max(0, min_p[0] + OFFSET_X - 100): min(W, max_p[0] + OFFSET_X + 100)]
    cv2.imwrite(lootrun_file + ".png", im)
    print(f"printed to {lootrun_file}.png")


def convert_blue(color: tuple[int, int, int], amount: float) -> tuple[int, int , int]:
    return int(color[2]*amount), color[1], int(color[2]*(1-amount))


if __name__ == "__main__":
    file = input('Input lootrun file: ')
    draw_path(file)
