from __future__ import annotations

import os
import sys
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
#from lootrun_pathfinder import config


@dataclass(frozen=True)
class Point3D:
    """
    An immutable point in 3D space.
    """
    x: int
    y: int
    z: int

    def __add__(self, p2: tuple[int, int, int] | Point3D) -> Point3D:
        return Point3D(self.x + p2[0], self.y + p2[1], self.z + p2[2])

    def __radd__(self, p2: tuple[int, int, int] | Point3D) -> Point3D:
        return self.__add__(p2)

    def __sub__(self, p2: tuple[int, int, int] | Point3D) -> Point3D:
        return Point3D(self.x - p2[0], self.y - p2[1], self.z - p2[2])

    def __rsub__(self, p2: tuple[int, int, int] | Point3D) -> Point3D:
        return Point3D(p2[0] - self.x, p2[1] - self.y, p2[2] - self.z)

    def __neg__(self) -> Point3D:
        return Point3D(-self.x, -self.y, -self.z)

    def __lt__(self, p2: tuple[int, int, int] | Point3D) -> bool:
        return self.x < p2[0] and self.y < p2[1] and self.z < p2[2]

    def __le__(self, p2: tuple[int, int, int] | Point3D) -> bool:
        return self.x <= p2[0] and self.y <= p2[1] and self.z <= p2[2]

    def __gt__(self, p2: tuple[int, int, int] | Point3D) -> bool:
        return self.x > p2[0] and self.y > p2[1] and self.z > p2[2]

    def __ge__(self, p2: tuple[int, int, int] | Point3D) -> bool:
        return self.x >= p2[0] and self.y >= p2[1] and self.z >= p2[2]

    def __getitem__(self, index: int) -> int:
        if not isinstance(index, int):
            raise TypeError(f"Type {type(index)} not a supported index type for Point3D.")

        match index:
            case 0:
                return self.x
            case 1:
                return self.y
            case 2:
                return self.z
            case _:
                raise IndexError(f"Index {index} out of bounds for Point3D.")

    def __len__(self):
        return 3

    def __iter__(self):
        yield self.x
        yield self.y
        yield self.z

    def __repr__(self):
        return f"({self.x}, {self.y}, {self.z})"

    def __hash__(self):
        return hash((self.x, self.y, self.z))

    def transposed(self, dx: int = 0, dy: int = 0, dz: int = 0) -> Point3D:
        """Return a new point that is transposed (moved) from the original point by the specified distance(s)."""
        return Point3D(self.x + dx, self.y + dy, self.z + dz)

    def dist(self, p2: Point3D) -> int:
        """Calculate the minimum path cost from self to p2."""
        dx = abs(p2.x - self.x)
        dy = p2.y - self.y
        dz = abs(p2.z - self.z)

        if dy < 0:
            dy = -dy * 10
        else:
            dy = dy * 20 # config.ASTAR_UP_COST

        if dx < dz:
            return dy + dx * 14 + (dz - dx) * 10
        else:
            return dy + dz * 14 + (dx - dz) * 10

    def chunk_pos(self) -> tuple[int, int]:
        """Get the coordinates of the chunk the point is in."""
        return self.x >> 4, self.z >> 4

    def region_pos(self) -> tuple[int, int]:
        """Get the region the point is in."""
        return self.x >> 9, self.z >> 9

    def to_json(self) -> dict[str, int]:
        return {'x': self.x, 'y': self.y, 'z': self.z}

    @classmethod
    def from_json(cls, json: dict[str, int]):
        return cls(int(json['x']), int(json['y']), int(json['z']))

    @classmethod
    def from_str(cls, string: str):
        return cls(*(int(s) for s in string[1:-1].split(",")))
