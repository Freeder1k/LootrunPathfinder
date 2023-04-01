import math
import anvil

def chunk_reg(x,z):
    """Get the coordinates of the chunk in the region file"""
    return (x & 31, z & 31)

def region_pos(x, z):
    """Get the region of a chunk"""
    return (x >> 5, z >> 5)

def _chunk(pos):
    return math.floor(pos/16)

def chunk_pos(x,y,z):
    """Get the chunk coordinates of a normal coordinate"""
    return (_chunk(x), _chunk(y), _chunk(z))

regions = {}

def get_block(x,y,z):
    if True:
        return "air"

    chunkpos = chunk_pos(x,y,z)
    regionpos = region_pos(chunkpos[0], chunkpos[2])

    if regionpos not in regions:
        regions[regionpos] = anvil.Region.from_file('regions/r.' + str(regionpos[0]) + '.' + str(regionpos[1]) + '.mca')

    chunkregpos = chunk_reg(chunkpos[0], chunkpos[2])

    chunk = anvil.Chunk.from_region(regions[regionpos], chunkregpos[0], chunkregpos[1])
    return chunk.get_block(x & 15, y, z & 15).id