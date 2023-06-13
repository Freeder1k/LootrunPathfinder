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
DIST_MATRIX_MAX_DIST_CALCULATIONS: Final = 2  # 30
DIST_MATRIX_MAX_BACKWARDS_DIST_CALCULATIONS: Final = 0  # 30
DIST_MATRIX_CHEST_PRIMARY_TIMEOUT: Final = 10  # 120
DIST_MATRIX_CHEST_SECONDARY_TIMEOUT: Final = 5  # 30
DIST_MATRIX_RECALCULATE_UNKNOWN_DISTS: Final = True
DIST_MATRIX_RECALCULATE_UNKNOWN_REVERSE_DISTS: Final = True

# astar pathfinding config
# TODO rename to something with blockmap
ASTAR_BAD_HEIGHT = 7  # If there are this many blocks of air underneath a block the cost to go up is what is set below. Set to < 3 to ignore
ASTAR_BAD_HEIGHT_COST = 100
ASTAR_UP_COST = 20  # horizontal costs are 10 for reference

# other config
SOLVE_TSP_EXTERNALLY: Final = False  # note: the method used to solve the tsp here uses a heuristic approach and is pretty slow
LOOTRUN_PATH_TIMEOUT: Final = 180
MULTITHREAD_CHUNKLOADING: Final = True
UNKNOWN_PATH_COST = 1000000
PASSABLE_BLOCKS: Final = {"minecraft:air",
                          "minecraft:cave_air",
                          "minecraft:void_air",
                          "minecraft:structure_void",
                          "minecraft:chest",
                          "minecraft:lava",
                          "minecraft:water",
                          "minecraft:fire",
                          "minecraft:oak_door",
                          "minecraft:spruce_door",
                          "minecraft:birch_door",
                          "minecraft:jungle_door",
                          "minecraft:acacia_door",
                          "minecraft:dark_oak_door",
                          "minecraft:wooden_door",
                          "minecraft:iron_door",
                          "minecraft:oak_trapdoor",
                          "minecraft:trapdoor",
                          "minecraft:iron_trapdoor",
                          "minecraft:ladder",
                          "minecraft:oak_button",
                          "minecraft:wooden_button",
                          "minecraft:stone_button",
                          "minecraft:lever",
                          "minecraft:grass",
                          "minecraft:fern",
                          "minecraft:tall_grass",
                          "minecraft:large_fern",
                          "minecraft:oak_sign",
                          "minecraft:sign",
                          "minecraft:torch",
                          }
TELEPORTS: Final = {Point3D(*k): Point3D(*v) for k, v in {
    # RODO
    (1061, 42, -5542): (1069, 42, -5535),
    (1069, 42, -5535): (1061, 42, -5542),
    (1242, 48, -5343): (1240, 48, -5343),
    (1272, 92, -5435): (1272, 92, -5437),
    (1272, 92, -5437): (1272, 92, -5435),
    (1461, 44, -5575): (1459, 44, -5575),
    (1459, 44, -5575): (1461, 44, -5575),
    (1471, 68, -5300): (1471, 69, -5298),
    (1351, 8, -5463): (1351, 138, -5463),
    (1351, 138, -5463): (1351, 8, -5463),
    (1388, 119, -5267): (1388, 6, -5267),
    (1388, 6, -5267): (1388, 119, -5267),
    (1257, 84, -5442): (1271, 92, -5434),
    (1438, 53, -5602): (1451, 14, -5491),
    (1668, 11, -5502): (1522, 62, -5428),
    (1125, 25, -5329): (1236, 40, -5343),
    (1442, 124, -5473): (1398, 148, -5477),
    (1597, 112, -4932): (1621, 168, -5062),
    (1531, 56, -5154): (1510, 38, -5157),
    (1104, 67, -5534): (1004, 114, -5534),
    (1004, 114, -5534): (1004, 67, -5534),
    (1556, 86, -5495): (1556, 165, -5495),
    (1556, 165, -5495): (1556, 86, -5495),
}.items()}
