import _pickle as pickle
import gc
import json
import math
import sys
import threading
from ast import literal_eval as make_tuple

import anvil
import numpy as np

import util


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

    def load_chunk(self, chunk_pos):
        chunk_x, chunk_z = chunk_pos
        if chunk_pos in self.chunks:
            return

        # chunk_data = np.zeros((16,256,16))
        chunk_data = np.zeros((16, 256, 16), dtype=bool)
        self.chunks[chunk_pos] = chunk_data.tolist()  # save in case an error pops up

        chunk_region = region_pos(chunk_x, chunk_z)

        if chunk_region not in self.regions:
            try:
                self.regions[chunk_region] = anvil.Region.from_file(
                    'regions/r.' + str(chunk_region[0]) + '.' + str(chunk_region[1]) + '.mca')
            except FileNotFoundError:
                util.log("Region (" + str(chunk_region[0]) + ", " + str(chunk_region[1]) + ") not found!")
                self.regions[chunk_region] = None

        if self.regions[chunk_region] == None:
            return

        curr_chunk_rel = chunk_reg(chunk_x, chunk_z)

        try:
            chunk = anvil.Chunk.from_region(self.regions[chunk_region], curr_chunk_rel[0], curr_chunk_rel[1])
        except anvil.errors.ChunkNotFound:
            util.log("Chunk (" + str(chunk_x) + ", " + str(chunk_z) + ") not found!")
            return

        sys.stdout.write("\rReading chunk.py (" + str(chunk_x) + ", " + str(chunk_z) + ")")

        threads = []
        for y in range(256):
            t = threading.Thread(target=self.read_slice, args=(y, chunk_data, chunk))
            threads.append(t)
            t.start()
        for t in threads:
            t.join()

        self.chunks[chunk_pos] = chunk_data.tolist()

        sys.stdout.write("\r                                             \r")

        return

    def read_slice(self, y, chunk_data, chunk):
        for x in range(16):
            for z in range(16):
                chunk_data[x][y][z] = self.block_type(chunk.get_block(x, y, z))

    def block_type(self, block):
        if block.id == "air" or block.id == "chest":
            return 1
        else:
            return 0

    def isPassable(self, x, y, z):
        if self.minx > x or x > self.maxx or 0 > y or y > 255 or self.minz > z or z > self.maxz:
            return False

        chunk_pos = chunkPos(x, z)

        if chunk_pos not in self.chunks:
            self.load_chunk(chunk_pos)

        blocktype = self.chunks[chunk_pos][x & 15][y][z & 15]
        return blocktype == 1

    def store_json(self):
        with open("world_data.json", "w") as fp:
            json.dump(dict((str(key), val) for key, val in self.chunks.items()), fp)

    def read_json(self):
        with open("world_data.json", "r") as fp:
            self.chunks = dict((make_tuple(key), val) for key, val in json.load(fp).items())

    def store(self):
        with open("world_data.pkl", "wb") as fp:
            gc.disable()
            pickle.dump(self.chunks, fp)
            gc.enable()

    def read(self):
        with open("world_data.pkl", "rb") as fp:
            gc.disable()
            self.chunks = pickle.load(fp)
            gc.enable()

    def chunkCount(self):
        return len(self.chunks)

    def chunk_loaded(self, chunk_pos):
        return chunk_pos in self.chunks

    def loaded_chunks(self):
        return self.chunks.keys()


def chunk_reg(x, z):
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
