from abc import ABC, abstractmethod

from typing import TypeVar

Node = TypeVar("Node")


class Graph(ABC):
    """
    A graph used in A* path calculation. It must define a `get_neighbors` function which returns all neighbors and the
    cost to reach them and a `h` function which returns a heuristic estimate for the cost between two nodes
    """

    @abstractmethod
    def get_neighbors(self, n: Node) -> tuple[Node, int]:
        """
        Get all neighboring nodes and their costs for the specified node.
        Returns
        -------
            A list of tuples in the form (neighbor, cost)
        """
        pass

    @abstractmethod
    def node_count(self) -> int:
        """Get the amount of nodes in the graph."""
        pass

    @abstractmethod
    def h(self, n1, n2) -> int:
        """
        Get a heuristic estimate for the cost from n1 to n2. This has to be <= the smallest cost between these two.
        """
        pass
