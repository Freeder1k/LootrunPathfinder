import math
import multiprocessing as mp
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import config, astar, util, block_manager, heuristics, bidirectional_astar
from lootrun_pathfinder.blockmap import Blockmap
from lootrun_pathfinder.point_3d import Point3D

terminated = False
g_tp_heuristics = {}
g_reverse_tp_heuristics = {}


def _split(start, end, segments):
    if segments == 0:
        return []
    x_delta = (end[0] - start[0]) / float(segments)
    y_delta = (end[1] - start[1]) / float(segments)
    z_delta = (end[2] - start[2]) / float(segments)
    return [Point3D(start[0] + i * x_delta, start[1] + i * y_delta, start[2] + i * z_delta) for i in range(segments)]


def _single_path(p1, p2, i, j, o_len):
    try:
        global terminated
        if not terminated:
            pfinder = bidirectional_astar.BidirectionalAStarTask(
                p1,
                Blockmap(config.TELEPORTS, g_tp_heuristics),
                Blockmap({v: k for k, v in config.TELEPORTS.items()}, g_reverse_tp_heuristics, True),
                True,
                task_id=i
            )
            pfinder.run(config.LOOTRUN_PATH_TIMEOUT, p2)
            path = pfinder.get_path(p2)
            if path is None:
                p_len = math.hypot(*[p2[i] - p1[i] for i in range(len(p1))]) * 10
                path = _split(p1, p2, int(p_len // 200))
                util.dlog("using split for", i, ":", p_len / 10)
            else:
                p_len = pfinder.get_dist(p2)

            util.log("Calculated path from chest", i, p1, "to", j, p2, "dist:", p_len / 10)
            if path is None:
                util.elog("Path from chest", i, p1, "to", j, p2, "is empty!")
                path = []

            if o_len != p_len:
                util.dlog("Distance from chest", i, p1, "to", j, p2, "is", p_len, "instead of", str(o_len) + ".")

            return path, p_len

            """pfinder = astar.AstarTask(p1, Blockmap(config.TELEPORTS, g_tp_heuristics), True, task_id=i)
            pfinder.run(config.LOOTRUN_PATH_TIMEOUT, p2)
            path = pfinder.get_path(p2)
            if path is None:
                # Try the other way
                pfinder = astar.AstarTask(p2,
                                          Blockmap({v: k for k, v in config.TELEPORTS.items()}, g_reverse_tp_heuristics, True)
                                          , True, task_id=i)
                pfinder.run(config.LOOTRUN_PATH_TIMEOUT, p1)
                path = pfinder.get_path(p1)
                if path is None:
                    p_len = math.hypot(*[p2[i] - p1[i] for i in range(len(p1))]) * 10
                    path = _split(p1, p2, int(p_len // 200))
                    util.dlog("using split for", i, ":", p_len / 10)
                else:
                    path.reverse()
                    p_len = pfinder.get_dist(p1)
                    util.dlog("using reverse for", i, ":", p_len / 10)
            else:
                p_len = pfinder.get_dist(p2)

            util.log("Calculated path from chest", i, p1, "to", j, p2, "dist:", p_len / 10)
            if path is None:
                util.elog("Path from chest", i, p1, "to", j, p2, "is empty!")
                path = []

            if o_len != p_len:
                util.dlog("Distance from chest", i, p1, "to", j, p2, "is", p_len, "instead of", str(o_len) + ".")

            return path, p_len"""
        else:
            return None
    except KeyboardInterrupt:
        util.dlog("Shutting down process with PID:", os.getpid())
        terminated = True
        return None


def _mp_initializer(lock: mp.Lock, barrier: mp.Barrier, chests: list[Point3D]):
    block_manager.lock = lock
    block_manager.load()
    util.dlog(f"Loaded {block_manager.chunk_count()} chunks.")
    global g_tp_heuristics, g_reverse_tp_heuristics
    g_tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, config.TELEPORTS, False) for p in chests}
    reverse_teleports = {v: k for k, v in config.TELEPORTS.items()}
    g_reverse_tp_heuristics = {p: heuristics.calculate_teleport_heuristics(p, reverse_teleports, True) for p in
                               chests}
    barrier.wait()


def calculate_path(chests: list[Point3D], permutation: list[int],
                   dist_matrix: list[list[int]]) -> tuple[list[Point3D], int]:
    point_data = []
    total_dist = 0

    p_count = max(1, min(config.MULTIPROCESSING_PROCESS_COUNT, os.cpu_count()))
    init_barrier = mp.Barrier(p_count + 1)
    with mp.Pool(processes=p_count,
                 initializer=_mp_initializer,
                 initargs=(block_manager.lock, init_barrier, chests)
                 ) as pool:
        init_barrier.wait()

        util.log("Calculating lootrun path...")

        res = []
        for i in range(len(chests)):
            p1 = permutation[i]
            p2 = permutation[(i + 1) % len(chests)]

            res.append(
                pool.apply_async(_single_path, args=(chests[p1], chests[p2], p1, p2, dist_matrix[p1][p2])))

        for p in res:
            (path, p_len) = p.get()
            point_data += path
            total_dist += p_len

    return point_data, total_dist


def calculate_path2(chests: list[Point3D], permutation: list[Point3D], all_paths: dict) -> tuple[list[Point3D], int]:
    point_data = []
    total_dist = 0

    res = []
    for i in range(len(chests)):
        p1 = permutation[i]
        p2 = permutation[(i + 1) % len(chests)]

        path = all_paths[p1][p2]

        if len(path) == 0:
            p_len = math.hypot(*[p2[i] - p1[i] for i in range(len(p1))]) * 10
            path = _split(p1, p2, int(p_len // 200))
            util.dlog("using split for", i, ":", p_len / 10)
        else:
            p_len = len(path) * 10

        res.append((path, p_len))

    for p in res:
        (path, p_len) = p
        point_data += path
        total_dist += p_len

    return point_data, total_dist