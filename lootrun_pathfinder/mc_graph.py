from functools import lru_cache

from networkx import DiGraph

from lootrun_pathfinder import block_manager, config
from lootrun_pathfinder.point_3d import Point3D

w1_dict = {"weight": 10}
w1_4_dict = {"weight": 14}
up_dict = {"weight": config.PATHFINDING_UP_COST}
bad_h_dict = {"weight": config.PATHFINDING_BAD_HEIGHT_COST}
DIRECTIONS_STRAIGHT = [(0, 0, 1),
                       (1, 0, 0),
                       (0, 0, -1),
                       (-1, 0, 0)]
DIRECTIONS_DIAGONAL = [(1, 0, 1),
                       (1, 0, -1),
                       (-1, 0, 1),
                       (-1, 0, -1)]


def is_above(u, height):
    for y_d in range(2, height + 1):
        c_pos = u.transposed(dy=-y_d)
        if not block_manager.is_passable(c_pos):
            return True
    return False


class MCAdj:
    def __init__(self, reverse=False):
        self.reverse = reverse
        self.special = {}

    @lru_cache(maxsize=100000)
    def __getitem__(self, node):
        if not isinstance(node, Point3D):
            raise TypeError(f"Only Point3D objects are allowed as nodes.")
        u = node
        adj = {}

        cardinal_incl = [False, False, False, False]
        for i, (dx, _, dz) in enumerate(DIRECTIONS_STRAIGHT):
            v = u.transposed(dx=dx, dz=dz)
            if block_manager.is_passable(v):
                adj[v] = w1_dict
                cardinal_incl[i] = True

        for i, (dx, _, dz) in enumerate(DIRECTIONS_DIAGONAL):
            if cardinal_incl[i - 1] and cardinal_incl[i]:
                v = u.transposed(dx=dx, dz=dz)
                if block_manager.is_passable(v):
                    adj[v] = w1_4_dict

        up = u.transposed(dy=1)
        down = u.transposed(dy=-1)
        if not self.reverse:
            if block_manager.is_passable(up):
                w = up_dict
                if block_manager.is_passable(down):
                    adj[down] = w1_dict
                    if is_above(u, config.PATHFINDING_BAD_HEIGHT):
                        w = bad_h_dict
                adj[up] = w
            elif block_manager.is_passable(down):
                adj[down] = w1_dict
        else:
            if block_manager.is_passable(up):
                adj[up] = w1_dict
            if block_manager.is_passable(down):
                w = up_dict
                if is_above(u, config.PATHFINDING_BAD_HEIGHT + 1):
                    w = bad_h_dict
                adj[down] = w

        return adj | self.special.get(node, {})

    def __iter__(self):
        raise NotImplementedError("Not implemented for this graph type")

    def __contains__(self, node):
        if not isinstance(node, Point3D):
            raise TypeError(f"Only Point3D objects are allowed as nodes.")
        return block_manager.is_passable(node)

    def items(self):
        raise NotImplementedError("Not implemented for this graph type")

    def add_special(self, node_u, node_v, weight):
        if node_u in self.special:
            self.special[node_u].update({node_v: {"weight": weight}})
        else:
            self.special[node_u] = {node_v: {"weight": weight}}


class MCNodes:
    def __contains__(self, node):
        if not isinstance(node, Point3D):
            raise TypeError(f"Only Point3D objects are allowed as nodes.")
        return block_manager.is_passable(node)

    def __getitem__(self, node):
        raise NotImplementedError("Not implemented for this graph type")

    def __iter__(self):
        raise NotImplementedError("Not implemented for this graph type")

    def __len__(self):
        raise NotImplementedError("Not implemented for this graph type")


class MCGraph(DiGraph):
    node_dict_factory = dict
    node_attr_dict_factory = dict  # Unused
    adjlist_outer_dict_factory = dict
    adjlist_inner_dict_factory = dict  # Unused
    edge_attr_dict_factory = dict  # Unused
    graph_attr_dict_factory = dict

    def __init__(self, **attr):
        self.graph = self.graph_attr_dict_factory()  # dictionary for graph attributes
        self._node = MCNodes()  # dictionary for node attr
        # We store two adjacency lists:
        # the predecessors of node n are stored in the dict self._pred
        # the successors of node n are stored in the dict self._succ=self._adj
        self._adj = MCAdj()  # empty adjacency dict successor
        self._pred = MCAdj(reverse=True)  # predecessor
        # Note: self._succ = self._adj  # successor
        # load graph attributes (must be after convert)
        self.graph.update(attr)

    def add_node(self, node_for_adding, **attr):
        raise NotImplementedError("Not implemented for this graph type")

    def add_nodes_from(self, nodes_for_adding, **attr):
        raise NotImplementedError("Not implemented for this graph type")

    def remove_node(self, n):
        raise NotImplementedError("Not implemented for this graph type")

    def remove_nodes_from(self, nodes):
        raise NotImplementedError("Not implemented for this graph type")

    def add_edge(self, u_of_edge, v_of_edge, **attr):
        u, v = u_of_edge, v_of_edge
        # add nodes
        if u not in self._succ:
            raise ValueError(f"{u} not a node")
        if v not in self._succ:
            raise ValueError(f"{v} not a node")
        # add the edge
        weight = attr.get("weight", 1)
        self._succ.add_special(u, v, weight)
        self._pred.add_special(v, u, weight)

    def add_edges_from(self, ebunch_to_add, **attr):
        raise NotImplementedError("Not implemented for this graph type")

    def remove_edge(self, u, v):
        raise NotImplementedError("Not implemented for this graph type")

    def remove_edges_from(self, ebunch):
        raise NotImplementedError("Not implemented for this graph type")
