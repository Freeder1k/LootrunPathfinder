import _pickle as pickle
import math
import os
import sys
from multiprocessing import Lock

import anvil
from anvil.errors import ChunkNotFound

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import util
from lootrun_pathfinder.chunk import Chunk


class Blockmap:
    _INSTANCE = None

    def __init__(self, lock):
        """
        This class supports singleton functionality (see method :func:`blockmap.Blockmap.get_instance`)
        Parameters
        ----------
        lock
        """
        self._regions = {}
        self._chunks = {}
        # self.minx, self.minz = (p * 16 for p in chunkPos(minx, minz))
        # self.maxx, self.maxz = ((p + 1) * 16 - 1 * 16 for p in chunkPos(maxx, maxz))
        self.lock = lock

    @classmethod
    def init_instance(cls, lock: Lock):
        if cls._INSTANCE is not None:
            util.elog("There is already a blockmap instance.")
        else:
            util.dlog("Creating new blockmap instance.")
            cls._INSTANCE = cls(lock)
        return cls._INSTANCE

    @classmethod
    def get_instance(cls):
        return cls._INSTANCE

    def get_chunk(self, chunk_pos) -> Chunk | None:
        if chunk_pos in self._chunks:
            return self._chunks[chunk_pos]

        chunk_x, chunk_z = chunk_pos

        chunk_region = region_pos(chunk_x, chunk_z)

        if chunk_region not in self._regions:
            try:
                self._regions[chunk_region] = anvil.Region.from_file(
                    '../data/regions/r.' + str(chunk_region[0]) + '.' + str(chunk_region[1]) + '.mca')
            except FileNotFoundError:
                util.log("Region (" + str(chunk_region[0]) + ", " + str(chunk_region[1]) + ") not found!")
                self._regions[chunk_region] = None

        if self._regions[chunk_region] is None:
            return None

        rel_pos = region_rel_chunk_pos(chunk_x, chunk_z)

        sys.stdout.write("\rReading chunk (" + str(chunk_x) + ", " + str(chunk_z) + ")")
        try:
            chunk = Chunk.from_region(self._regions[chunk_region], *rel_pos)
        except anvil.errors.ChunkNotFound:
            sys.stdout.write("\r                                             \r")
            util.log("Chunk (" + str(chunk_x) + ", " + str(chunk_z) + ") not found!")
            return None

        sys.stdout.write("\r                                             \r")
        return chunk

    def load_chunk(self, chunk_pos):
        if chunk_pos not in self._chunks:
            self._chunks[chunk_pos] = self.get_chunk(chunk_pos)
        return self._chunks[chunk_pos]

    def is_passable(self, x, y, z):
        # if self.minx > x or x > self.maxx or 0 > y or y > 255 or self.minz > z or z > self.maxz:
        #    return False
        if 0 > y or y > 255:
            return False

        chunk = self.load_chunk(chunkPos(x, z))
        return False if chunk is None else chunk.is_passable(x, y, z)

    @staticmethod
    def _get_stored_blockmap() -> dict:
        res = None
        if os.path.exists("../data/blockmap.pkl"):
            with open("../data/blockmap.pkl", "rb") as fp:
                with util.NoGC():
                    res = pickle.load(fp)
        return {} if res is None else res

    def load(self):
        with self.lock:
            self._chunks.update(self._get_stored_blockmap())

    def store(self):
        with self.lock:
            data = self._get_stored_blockmap()
            data.update(self._chunks)
            with open("../data/blockmap.pkl", "wb") as fp:
                with util.NoGC():
                    pickle.dump(data, fp)

    def load_and_store(self):
        with self.lock:
            self._chunks.update(self._get_stored_blockmap())
            with open("../data/blockmap.pkl", "wb") as fp:
                with util.NoGC():
                    pickle.dump(self._chunks, fp)

    def chunkCount(self):
        return sum(self._chunks[k] is not None for k in self._chunks)

    def loaded_chunks(self):
        return [k for k in self._chunks if self._chunks[k] is not None]


def region_rel_chunk_pos(x, z):
    """Get the coordinates of the chunk.py in the region file"""
    return x & 31, z & 31


def region_pos(x, z):
    """Get the region of a chunk.py"""
    return x >> 5, z >> 5


def chunkPos(x, z):
    """Get the chunk.py coordinates of a normal coordinate"""
    return math.floor(x / 16), math.floor(z / 16)
