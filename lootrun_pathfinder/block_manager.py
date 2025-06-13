import os
import pickle
import sys
import time
from typing import Final

import anvil
from anvil.errors import ChunkNotFound

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import util
from lootrun_pathfinder.chunk import Chunk
from lootrun_pathfinder.point_3d import Point3D

lock = None
file: Final = "data/blockdata.pkl"
_regions = {}
_chunks = {}
_unsaved_chunks = 0


# TODO create region system

def _load_chunk(chunk_pos) -> Chunk | None:
    chunk_x, chunk_z = chunk_pos
    chunk_region = (chunk_x >> 5, chunk_z >> 5)

    if chunk_region not in _regions:
        try:
            _regions[chunk_region] = anvil.Region.from_file(
                'data/regions/r.' + str(chunk_region[0]) + '.' + str(chunk_region[1]) + '.mca')
        except FileNotFoundError:
            util.log("Region (" + str(chunk_region[0]) + ", " + str(chunk_region[1]) + ") not found!")
            _regions[chunk_region] = None

    if _regions[chunk_region] is None:
        _chunks[chunk_pos] = None
        return None

    sys.stdout.write("\rReading chunk (" + str(chunk_x) + ", " + str(chunk_z) + ")")
    try:
        chunk = Chunk.from_region(_regions[chunk_region], chunk_x & 31, chunk_z & 31)
    except anvil.errors.ChunkNotFound:
        util.log("Chunk (" + str(chunk_x) + ", " + str(chunk_z) + ") not found!")
        _chunks[chunk_pos] = None
        return None
    except Exception as e:
        util.elog(f"Error loading chunk ({chunk_x}, {chunk_z}), ({chunk_x & 31}, {chunk_z & 31}) in region {chunk_region}: {e}")
        _chunks[chunk_pos] = None
        return None

    sys.stdout.write("\r                                                       \r")

    _chunks[chunk_pos] = chunk
    global _unsaved_chunks
    _unsaved_chunks += 1

    if _unsaved_chunks > 100:
        util.dlog("Storing unsaved chunks...")
        start = time.time()
        load_and_store()
        end = time.time()
        util.dlog("Store time:" + str(end - start) + "s")
        _unsaved_chunks = 0
        util.dlog(f"Total loaded chunks: {chunk_count()}")

    return chunk

def get_chunk(chunk_pos) -> Chunk | None:
    if chunk_pos not in _chunks:
        _load_chunk(chunk_pos)

    return _chunks[chunk_pos]

def is_passable(pos: Point3D) -> bool:
    if pos.y & ~255:  # 0 <= y < 256
        return False

    chunk = get_chunk(pos.chunk_pos())

    return False if chunk is None else chunk.is_passable(pos)


def _get_stored_blockdata() -> dict:
    res = None
    if os.path.exists(file):
        with open(file, "rb") as fp:
            with util.NoGC():
                res = pickle.load(fp)
    return {} if res is None else res


def load():
    with lock:
        _chunks.update(_get_stored_blockdata())


def store():
    with lock:
        data = _get_stored_blockdata()
        data.update({k: v for k, v in _chunks.items() if v is not None})
        with open(file, "wb") as fp:
            with util.NoGC():
                pickle.dump(data, fp)


def load_and_store():
    with lock:
        _chunks.update(_get_stored_blockdata())
        with open(file, "wb") as fp:
            with util.NoGC():
                pickle.dump({k: v for k, v in _chunks.items() if v is not None}, fp)


def chunk_count() -> int:
    return sum(v is not None for k, v in _chunks.items())
