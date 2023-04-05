import _pickle as pickle
import gc
import math
import sys

import anvil
from anvil.errors import ChunkNotFound

import util
from chunk import Chunk


# TODO make thread/multiprocess safe!!

class Blockmap:
    def __init__(self, minx, minz, maxx, maxz):
        self.regions = {}
        self.chunks = {}
        self.minchunk = chunkPos(minx, minz)
        self.maxchunk = chunkPos(maxx, maxz)
        self.minx = self.minchunk[0] * 16
        self.minz = self.minchunk[1] * 16
        self.maxx = (self.maxchunk[0] + 1) * 16 - 1
        self.maxz = (self.maxchunk[1] + 1) * 16 - 1

    def get_chunk(self, chunk_pos) -> Chunk | None:
        if chunk_pos in self.chunks:
            return self.chunks[chunk_pos]

        chunk_x, chunk_z = chunk_pos

        chunk_region = region_pos(chunk_x, chunk_z)

        if chunk_region not in self.regions:
            try:
                self.regions[chunk_region] = anvil.Region.from_file(
                    'regions/r.' + str(chunk_region[0]) + '.' + str(chunk_region[1]) + '.mca')
            except FileNotFoundError:
                util.log("Region (" + str(chunk_region[0]) + ", " + str(chunk_region[1]) + ") not found!")
                self.regions[chunk_region] = None

        if self.regions[chunk_region] is None:
            return None

        rel_pos = region_rel_chunk_pos(chunk_x, chunk_z)

        sys.stdout.write("\rReading chunk.py (" + str(chunk_x) + ", " + str(chunk_z) + ")")
        try:
            chunk = Chunk.from_region(self.regions[chunk_region], *rel_pos)
        except anvil.errors.ChunkNotFound:
            sys.stdout.write("\r                                             \r")
            util.log("Chunk (" + str(chunk_x) + ", " + str(chunk_z) + ") not found!")
            return None

        sys.stdout.write("\r                                             \r")

        return chunk

    def load_chunk(self, chunk_pos):
        if chunk_pos not in self.chunks:
            self.chunks[chunk_pos] = self.get_chunk(chunk_pos)

    def isPassable(self, x, y, z):
        if self.minx > x or x > self.maxx or 0 > y or y > 255 or self.minz > z or z > self.maxz:
            return False

        chunk_pos = chunkPos(x, z)

        self.load_chunk(chunk_pos)

        return self.chunks[chunk_pos][x & 15][y][z & 15]

    def store(self):
        with open("world_data.pkl", "wb") as fp:
            gc.disable()
            pickle.dump(self.chunks, fp)
            gc.enable()

    def load(self):
        with open("world_data.pkl", "rb") as fp:
            gc.disable()
            self.chunks = pickle.load(fp)
            gc.enable()

    def chunkCount(self):
        return sum(self.chunks[k] is not None for k in self.chunks)

    def loaded_chunks(self):
        return [k for k in self.chunks if self.chunks[k] is not None]


def region_rel_chunk_pos(x, z):
    """Get the coordinates of the chunk.py in the region file"""
    return (x & 31, z & 31)


def region_pos(x, z):
    """Get the region of a chunk.py"""
    return (x >> 5, z >> 5)


def chunkPos(x, z):
    """Get the chunk.py coordinates of a normal coordinate"""
    return (math.floor(x / 16), math.floor(z / 16))


def debug():
    # bap = BlockMap(400, -1175, 1500 , -180)
    bap = Blockmap(400, -1007, 416, -993)
    bap.read()
    bap.load_chunk(chunkPos(400, -1007))
    # print(bap.chunks)
    # print(sys.getsizeof(bap.chunks))
    # for key, val in bap.chunks.items():
    #    bap.chunks[key] = np.array(val) == 1
    print(sys.getsizeof(bap.chunks))
    print(type(bap.chunks[chunkPos(400, -1007)][0][100][0]))
    bap.store()
    # bap.chunks = None
    # bap.read()
    # print(bap.chunks)
    # print(bap.isPassable(400, 0, -1000))

# debug()
