import os
import sys
from typing import TypeVar, Any

T = TypeVar("T", int, float)


def floyd_warshall(dist_matrix: list[list[T]]) -> list[list[T]]:
    node_count = len(dist_matrix)
    for k in range(node_count):
        for i in range(node_count):
            for j in range(node_count):
                if dist_matrix[i][j] > dist_matrix[i][k] + dist_matrix[k][j]:
                    dist_matrix[i][j] = dist_matrix[i][k] + dist_matrix[k][j]
    return dist_matrix
