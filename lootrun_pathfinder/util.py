import gc
import math
import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import config


def dist(p1, p2):
    """Calculate the distance between to n-dimensional points."""
    if len(p1) != len(p2):
        return -1
    dp = [p2[i] - p1[i] for i in range(len(p1))]
    return math.hypot(*dp)


def log(*args):
    print(end="\r")
    print("[" + datetime.now().strftime("%H:%M:%S") + "]", *args)
    if config.LOG_FILE:
        with open(config.LOG_FILE_NAME, 'a') as f:
            print("[" + datetime.now().strftime("%H:%M:%S") + "]", *args, file=f)


def dlog(*args):
    if config.DEBUG:
        print(end="\r")
        print("\033[90;40m" + "[" + datetime.now().strftime("%H:%M:%S") + "] (DEBUG)", *args, end="\033[97;40m\n")
        if config.LOG_FILE:
            with open(config.LOG_FILE_NAME, 'a') as f:
                print("[" + datetime.now().strftime("%H:%M:%S") + "] (DEBUG)", *args, file=f)


def elog(*args):
    print(end="\r")
    print("\033[91;40m" + "[" + datetime.now().strftime("%H:%M:%S") + "] (ERROR)", *args, end="\033[97;40m\n")
    if config.LOG_FILE:
        with open(config.LOG_FILE_NAME, 'a') as f:
            print("[" + datetime.now().strftime("%H:%M:%S") + "] (ERROR)", *args, file=f)


class NoGC:
    """
    Temporarily disable the garbage collector
    """

    def __enter__(self):
        gc.enable()

    def __exit__(self, *args):
        gc.disable()
