from multiprocessing import Lock

import numpy as np

from lootrun_pathfinder import block_manager


def build_block_mask(x_min, x_max, z_min, z_max):
    """
    Build a block mask for the given coordinates. This is expanded to fill out to chunk boundaries.

    Parameters
    ----------
    x_min : int
        Minimum x-coordinate (inclusive).
    x_max : int
        Maximum x-coordinate (exclusive).
    z_min : int
        Minimum z-coordinate (inclusive).
    z_max : int
        Maximum z-coordinate (exclusive).

    Returns
    -------
    np.ndarray
        A boolean mask where `True` indicates passable blocks and `False` indicates solid blocks.
    """
    # Ensure coordinates are chunk borders
    x_min = (x_min >> 4) << 4
    x_max = ((x_max + 15) >> 4) << 4
    z_min = (z_min >> 4) << 4
    z_max = ((z_max + 15) >> 4) << 4

    # Create a mask with the shape of the area, initialized to False (solid blocks)
    mask = np.zeros((x_max - x_min, 256, z_max - z_min), dtype=bool)

    # Iterate through chunks first, then sections and update the mask accordingly
    for chunk_x in range(x_min >> 4, (x_max + 15) >> 4):
        for chunk_z in range(z_min >> 4, (z_max + 15) >> 4):
            chunk_pos = (chunk_x, chunk_z)
            chunk = block_manager.get_chunk(chunk_pos)
            if chunk is None:
                continue
            for section_y in range(16):
                section = chunk.get_section(section_y)
                section_mask = section.get_block_mask()
                if section_mask is None:
                    continue

                # Convert section_mask to NumPy array and reshape and transpose
                section_array = np.frombuffer(section_mask.unpack(), dtype=np.uint8).astype(bool).reshape(16, 16, 16).transpose((2, 0, 1))
                # Global coordinates
                x0 = (chunk_x << 4) - x_min
                y0 = section_y << 4
                z0 = (chunk_z << 4) - z_min

                # Update the main mask
                mask[x0:x0 + 16, y0:y0 + 16, z0:z0 + 16] = section_array

    return mask
