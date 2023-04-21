import gc
import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import config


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
        gc.disable()

    def __exit__(self, *args):
        gc.enable()
