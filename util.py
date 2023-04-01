import math
import os
import time
from datetime import datetime

import config

def dist(p1, p2):
    """Calculate the distance between to n-dimensional points."""
    if len(p1) != len(p2):
        return -1
    dp = [p2[i] - p1[i] for i in range(len(p1))]
    return math.hypot(*dp)


def astar_dist(p1, p2):
    x = abs(p1[0] - p2[0])
    y = abs(p1[1] - p2[1])
    z = abs(p1[2] - p2[2])
    if x < z:
        return 10 * y + 14 * x + 10 * (z - x)
    else:
        return 10 * y + 14 * z + 10 * (x - z)


def log(*args):
    print("\r[" + datetime.now().strftime("%H:%M:%S") + "]", *args)
    if config.LOG_FILE:
        with open(config.LOG_FILE_NAME, 'a') as f:
            print("\r[" + datetime.now().strftime("%H:%M:%S") + "]", *args, file=f)


def dlog(*args):
    if config.DEBUG:
        print("\r[" + datetime.now().strftime("%H:%M:%S") + "] (DEBUG)", *args)
        if config.LOG_FILE:
            with open(config.LOG_FILE_NAME, 'a') as f:
                print("\r[" + datetime.now().strftime("%H:%M:%S") + "] (DEBUG)", *args, file=f)
