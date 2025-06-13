"""
Stripped down version of https://github.com/Intergalactyc/anvil-new/blob/master/anvil/chunk.py
"""
import concurrent.futures
import os
import sys
from typing import Union, Generator, Final

from anvil import Region
from anvil.errors import ChunkNotFound, OutOfBoundsCoordinates
from bitarray import frozenbitarray
from nbt import nbt


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lootrun_pathfinder import config, util
from lootrun_pathfinder.point_3d import Point3D


class Section:
    __slots__ = '_blocks'

    def __init__(self, nbt_data: nbt.NBTFile | None):
        if nbt_data is None:
            self._blocks = None
        else:
            self._blocks = frozenbitarray(self._data_generator(nbt_data))
            assert len(self._blocks) == 4096

    def is_passable(self, x, y, z):
        if self._blocks is None:
            return False
        return self._blocks[(y << 8) | (z << 4) | x]

    def get_block_mask(self) -> Union[frozenbitarray, None]:
        """
        Returns a bitmask of the blocks in this section.

        Returns
        -------
        :class:`bitarray.frozenbitarray`
            A bitmask where `True` indicates passable blocks and `False` indicates solid blocks.
        None
            If the section has never been loaded.
        """
        return self._blocks

    @staticmethod
    def _data_generator(nbt_data: nbt.NBTFile) -> Generator[bool, None, None]:
        """
        Returns a generator that checks the passability of every block in the section

        Parameters
        ----------
        nbt_data
            A section NBT tag.

        Yields
        ------
        :class:`bool`
        """
        index = 0

        states = nbt_data['block_states']['data'].value
        palette = nbt_data['block_states']['palette']

        bits = max((len(palette) - 1).bit_length(), 4)

        state = index // (64 // bits)

        data = states[state]
        if data < 0:
            data += 2 ** 64

        bits_mask = 2 ** bits - 1

        offset = index % (64 // bits) * bits

        data_len = 64 - offset
        data >>= offset

        while index < 4096:
            if data_len < bits:
                state += 1
                new_data = states[state]
                if new_data < 0:
                    new_data += 2 ** 64
                data = new_data
                data_len = 64

            palette_id = data & bits_mask
            block = palette[palette_id]['Name'].value
            yield block in config.PASSABLE_BLOCKS

            index += 1
            data >>= bits
            data_len -= bits

    @classmethod
    def from_chunk(cls, chunk: nbt.NBTFile, y):
        if y < 0 or y > 16:
            raise OutOfBoundsCoordinates(f'Y ({y!r}) must be in range of 0 to 15')

        section = None

        try:
            for s in chunk["sections"]:
                if s['Y'].value == y:
                    section = s
        except KeyError:
            util.dlog("[ERROR] Key error for section", chunk['xPos'], y, chunk['zPos'])
            return None

        if section is None or 'block_states' not in section:
            util.dlog("[ERROR] Section", chunk['xPos'], y, chunk['zPos'], "invalid")
            return impassable_section

        if 'data' not in section['block_states']:
            block = section['block_states']['palette'][0]['Name']
            if block in config.PASSABLE_BLOCKS:
                return passable_section
            else:
                return impassable_section

        return cls(section)


class FilledSection(Section):
    __slots__ = ('_blocks', 'passable')

    def __init__(self, passable: bool):
        super().__init__(None)
        self.passable = passable

    def is_passable(self, x, y, z):
        return self.passable


passable_section: Final = FilledSection(True)
impassable_section: Final = FilledSection(False)


class Chunk:
    """
    Represents a chunk from a ``.mca`` file.

    Note that this is read only.

    Attributes
    ----------
    sections: :class:`tuple[Section]`
        Chunk's sections
    """
    __slots__ = 'sections'

    def __init__(self, nbt_data: nbt.NBTFile):
        if config.MULTITHREAD_CHUNKLOADING:
            with concurrent.futures.ThreadPoolExecutor() as executor:
                futures = [executor.submit(Section.from_chunk, nbt_data, y) for y in range(16)]
                self.sections = tuple(f.result() for f in futures)
        else:
            self.sections = tuple(Section.from_chunk(nbt_data, y) for y in range(16))

    def get_section(self, y: int) -> Section:
        """
        Returns the section at given y index

        Parameters
        ----------
        y
            Section Y index

        Raises
        ------
        anvil.OutOfBoundsCoordinates
            If Y is not in range of -4 to 19
        """
        if y < 0 or y > 16:
            raise OutOfBoundsCoordinates(f'Y ({y!r}) must be in range of 0 to 15')

        return self.sections[y]

    def is_passable(self, pos:Point3D):
        return self.sections[pos.y >> 4].is_passable(pos.x & 15, pos.y & 15, pos.z & 15)

    @classmethod
    def from_region(cls, region: Union[str, Region], chunk_x: int, chunk_z: int):
        """
        Creates a new chunk from region and the chunk's X and Z

        Parameters
        ----------
        region
            Either a :class:`anvil.Region` or a region file name (like ``r.0.0.mca``)
        chunk_x
            x relative position of the chunk in the region
        chunk_z
            z relative position of the chunk in the region

        Raises
        ----------
        anvil.ChunkNotFound
            If a chunk is outside this region or hasn't been generated yet
        """
        if isinstance(region, str):
            region = Region.from_file(region)
        nbt_data = region.chunk_data(chunk_x, chunk_z)
        if nbt_data is None:
            raise ChunkNotFound(f'Could not find chunk ({chunk_x}, {chunk_z})')
        return cls(nbt_data)
