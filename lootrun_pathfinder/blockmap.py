import _pickle as pickle
import os
import sys
from multiprocessing import Lock

import anvil
from anvil.errors import ChunkNotFound

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import util
from lootrun_pathfinder.chunk import Chunk
from lootrun_pathfinder.point_3d import Point3D


# TODO create region system

class Blockmap:
    _INSTANCE = None

    def __init__(self, lock: Lock):
        """
        This class supports singleton functionality (see method :func:`blockmap.Blockmap.get_instance`)

        Parameters
        ----------
        lock
            The lock to use when multiple instances are used while multiprocessing.
        """
        self._regions = {}
        self._chunks = {}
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

    def _load_chunk(self, chunk_pos) -> Chunk | None:
        chunk_x, chunk_z = chunk_pos
        chunk_region = (chunk_x >> 5, chunk_z >> 5)

        if chunk_region not in self._regions:
            try:
                self._regions[chunk_region] = anvil.Region.from_file(
                    '../data/regions/r.' + str(chunk_region[0]) + '.' + str(chunk_region[1]) + '.mca')
            except FileNotFoundError:
                util.log("Region (" + str(chunk_region[0]) + ", " + str(chunk_region[1]) + ") not found!")
                self._regions[chunk_region] = None

        if self._regions[chunk_region] is None:
            return None

        sys.stdout.write("\rReading chunk (" + str(chunk_x) + ", " + str(chunk_z) + ")")
        try:
            chunk = Chunk.from_region(self._regions[chunk_region], chunk_x & 31, chunk_z & 31)
        except anvil.errors.ChunkNotFound:
            util.log("Chunk (" + str(chunk_x) + ", " + str(chunk_z) + ") not found!")
            return None

        sys.stdout.write("\r                                                       \r")
        self._chunks[chunk_pos] = chunk
        return chunk

    def is_passable(self, pos: Point3D) -> bool:
        if pos.y & ~255:  # 0 <= y < 256
            return False

        chunk = self._chunks.get(pos.chunk_pos(), self._load_chunk(pos.chunk_pos()))

        return False if chunk is None else chunk.is_passable(pos)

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

    def chunkCount(self) -> int:
        return sum(self._chunks[k] is not None for k in self._chunks)
