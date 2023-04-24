import os
import sys
from typing import Final

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder.point_3d import Point3D

# general config
DEBUG = True
MULTIPROCESSING_PROCESS_COUNT = 7
LOG_FILE: Final = True
LOG_FILE_NAME: Final = "../pfinder.log"

# distance matrix config
DIST_MATRIX_MAX_DIST_CALCULATIONS: Final = 20
DIST_MATRIX_MAX_BACKWARDS_DIST_CALCULATIONS: Final = 20
DIST_MATRIX_CHEST_PRIMARY_TIMEOUT: Final = 90
DIST_MATRIX_CHEST_SECONDARY_TIMEOUT: Final = 5
DIST_MATRIX_RECALCULATE_UNKNOWN_DISTS: Final = False
DIST_MATRIX_RECALCULATE_UNKNOWN_REVERSE_DISTS: Final = False

# astar pathfinding config
# TODO rename to something with blockmap
ASTAR_BAD_HEIGHT = 7  # If there are this many blocks of air underneath a block the cost to go up is what is set below. Set to < 3 to ignore
ASTAR_BAD_HEIGHT_COST = 100
ASTAR_UP_COST = 20  # horizontal costs are 10 for reference

# other config
SOLVE_TSP_EXTERNALLY: Final = False  # note: the method used to solve the tsp here uses a heuristic approach and is pretty slow
LOOTRUN_PATH_TIMEOUT: Final = 120
MULTITHREAD_CHUNKLOADING: Final = True
UNKNOWN_PATH_COST = 1000000
PASSABLE_BLOCKS: Final = ("minecraft:air", "minecraft:chest", "minecraft:structure_void")
TELEPORTS: Final = {Point3D(*k): Point3D(*v) for k, v in {
    (839, 42, -721): (877, 83, -818),
    (743, 145, -924): (740, 145, -924),
    (722, 141, -982): (764, 157, -974),
    (891, 85, -1113): (887, 85, -1118),
    (977, 96, -1175): (947, 90, -1042),
    (1355, 73, -1117): (1286, 107, -1042),
    (1291, 81, -863): (1291, 82, -854),
    (1234, 91, -1092): (1234, 106, -1035),
    (1234, 106, -1035): (1234, 91, -1092),
    (1210, 73, -1060): (1166, 85, -926),
    (1166, 85, -926): (1210, 73, -1060),
    (1242, 75, -957): (1222, 86, -986),
    (1222, 86, -986): (1242, 75, -957),
    (1223, 70, -1005): (1277, 83, -1049),
    (1233, 111, -1032): (1291, 80, -960),
    (1291, 80, -960): (1233, 111, -1032),
    (1248, 76, -938): (1258, 76, -926),
    (1258, 76, -926): (1248, 76, -938),
    (1291, 81, -864): (1291, 82, -853),
    (1291, 82, -853): (1291, 81, -864),
    (1291, 87, -772): (1292, 87, -708),
    (1292, 87, -708): (1291, 87, -772),
    (1318, 123, -463): (981, 73, -678),
    (1291, 87, -770): (1291, 87, -765),
    (1427, 120, -990): (1377, 143, -1038),
    (1170, 85, -1159): (1172, 85, -1161),
    (1172, 85, -1161): (1170, 85, -1159),
    (1283, 76, -1126): (1159, 135, -1090),
    (1090, 60, -675): (1052, 81, -658),
    (910, 37, -413): (987, 78, -430),
    (1153, 124, -271): (1153, 124, -266),
    (1155, 124, -257): (1091, 135, -343),
    (487, 94, -306): (492, 106, -308),
    (492, 106, -308): (487, 94, -306),
    (509, 94, -416): (507, 94, -416),
    (507, 94, -416): (509, 94, -416),
    (505, 83, -566): (505, 83, -570),
    (505, 83, -570): (505, 83, -566),
    (669, 77, -600): (672, 77, -600),
    (672, 77, -600): (669, 77, -600),
    (732, 101, -392): (732, 89, -397),
    (732, 88, -395): (732, 88, -392),
    (766, 58, -474): (828, 84, -439),
    (747, 63, -750): (844, 84, -661)
}.items()}
