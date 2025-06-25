import os
import sys
from typing import Final

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder.point_3d import Point3D

# general config
DEBUG = True
MULTIPROCESSING_PROCESS_COUNT = 1
LOG_FILE: Final = True
LOG_FILE_NAME: Final = "pfinder.log"

# distance matrix config
DIST_MATRIX_MAX_DIST_CALCULATIONS: Final = 10  # 30
DIST_MATRIX_MAX_BACKWARDS_DIST_CALCULATIONS: Final = 10  # 30
DIST_MATRIX_CHEST_PRIMARY_TIMEOUT: Final = 240
DIST_MATRIX_CHEST_SECONDARY_TIMEOUT: Final = 20
DIST_MATRIX_RECALCULATE_UNKNOWN_DISTS: Final = False
DIST_MATRIX_RECALCULATE_UNKNOWN_REVERSE_DISTS: Final = False

# astar pathfinding config
# TODO rename to something with blockmap
PATHFINDING_BAD_HEIGHT = 7  # If there are this many blocks of air underneath a block the cost to go up is what is set below. Set to < 3 to ignore
PATHFINDING_BAD_HEIGHT_COST = 100
PATHFINDING_UP_COST = 20  # horizontal costs are 10 for reference

# other config
USE_CONCORDE: Final = False  # note: if false, ortools is used, which returns a heuristic approximation and not the optimal solution
LOOTRUN_PATH_TIMEOUT: Final = 360
MULTITHREAD_CHUNKLOADING: Final = True
UNKNOWN_PATH_COST = 10000000
PASSABLE_BLOCKS: Final = {"minecraft:air",
                          "minecraft:cave_air",
                          "minecraft:void_air",
                          "minecraft:structure_void",
                          "minecraft:chest",
                          "minecraft:trapped_chest",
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
                          "minecraft:oak_pressure_plate",
                          "minecraft:wooden_pressure_plate",
                          "minecraft:stone_pressure_plate",
                          "minecraft:lever",
                          "minecraft:grass",
                          "minecraft:fern",
                          "minecraft:tall_grass",
                          "minecraft:large_fern",
                          "minecraft:oak_sign",
                          "minecraft:sign",
                          "minecraft:torch",
                          "minecraft:flowing_water",
                          }
TELEPORTS: Final = {Point3D(*k): Point3D(*v) for k, v in {
    # Suppression
    (868, 67, -5061): (859, 77, -5198),
    (248, 104, -5426): (240, 123, -5416),
    (-444, 17, -5343): (-446, 17, -5345),
    (-442, 2, -5418): (-442, 2, -5423),
    (-883, 21, -6212): (-893, 52, -6216),
    (-224, 16, -5580): (-280, 49, -5562),
    (-166, 26, -4860): (-168, 35, -4857),
    (-974, 9, -5462): (-987, 43, -5549),
    (-158, 14, -4659): (-131, 14, -4640),
    (-417, 16, -5509): (-417, 17, -5512),
    (-411, 19, -5561): (-411, 7, -5561),
    (-411, 7, -5574): (-394, 44, -5431),
    (-1223, 9, -4890): (-1227, 68, -4861),
    (-735, 8, -5276): (-751, 51, -5296),
    (-884, 60, -4174): (-1025, 61, -4380),

    (-1035, 73, -4339): (-857, 59, -5986),
    (-857, 59, -5986): (-1035, 73, -4339),
    (1015, 12, -5094): (244, 6, -5242),
    (244, 6, -5242): (1015, 12, -5094),
    (-480, 47, -4923): (803, 77, -5064),
    (-479, 47, -4918): (-302, 103, -4444),
    (-479, 47, -4904): (1060, 20, -5106),
    (-384, 132, -4464): (-456, 132, -4464),
    (-456, 132, -4464): (-384, 132, -4464),

    (877, 64, -5052): (-199, 105, -4947),
    (253, 105, -5426): (-200, 105, -4947),
    (-437, 15, -5377): (-201, 105, -4947),
    (-875, 126, -6262): (-202, 105, -4947),
    (-881, 22, -6215): (-203, 105, -4947),
    (-230, 16, -5580): (-204, 105, -4947),
    (-164, 26, -4865): (-205, 105, -4947),
    (-499, 73, -5272): (-206, 105, -4947),
    (-485, 75, -5318): (-207, 105, -4947),
    (-969, 9, -5469): (-208, 105, -4947),
    (-165, 14, -4658): (-209, 105, -4947),
    (-411, 9, -5567): (-210, 105, -4947),
    (-782, 97, -5029): (-211, 105, -4947),
    (-1222, 6, -4873): (-212, 105, -4947),
    (-656, 12, -5326): (-213, 105, -4947),
    (-727, 9, -5274): (-214, 105, -4947),
    (-749, 20, -5460): (-215, 105, -4947),
    (-881, 61, -4171): (-216, 105, -4947),
}.items()}


