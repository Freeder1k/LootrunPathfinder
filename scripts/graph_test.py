import matplotlib.pyplot as plt
import networkx as nx
import networkx.algorithms.approximation.traveling_salesman as tsp
import networkx.convert as convert
from networkx.classes.digraph import *
from networkx.algorithms.shortest_paths.weighted import bidirectional_dijkstra


class ThinGraph(nx.DiGraph):
    all_edge_dict = {"weight": 1}

    def single_edge_dict(self):
        return {}

    edge_attr_dict_factory = single_edge_dict


class FGraph(nx.DiGraph):
    straight_edge_dict = {"weight": 1}
    diag_edge_dict = {"weight": 1.4}

    def adj_dict_factory(self):
        return {2: self.straight_edge_dict}

    adjlist_inner_dict_factory = adj_dict_factory


w1_dict = {"weight": 1}
w1_4_dict = {"weight": 1.4}
DIRECTIONS = [((0, 1), w1_dict),
              ((1, 0), w1_dict),
              ((0, -1), w1_dict),
              ((-1, 0), w1_dict),
              ((1, 1), w1_4_dict),
              ((1, -1), w1_4_dict),
              ((-1, 1), w1_4_dict),
              ((-1, -1), w1_4_dict)]


class MCAdj:
    def __init__(self, size):
        self.size = size
        self.special = {}

    def __getitem__(self, node):
        x, z = node
        return self.special.get(node, {}) | {((x + dx), (z + dz)): w for (dx, dz), w in DIRECTIONS if
                                             0 <= x + dx < self.size and 0 <= z + dz < self.size}

    def __iter__(self):
        raise NotImplementedError("Not implemented for this graph type")
        return iter((x, z) for x in range(self.size) for z in range(self.size))

    def items(self):
        raise NotImplementedError("Not implemented for this graph type")
        return ((node, self[node]) for node in self)

    def add_special(self, node_u, node_v, weight):
        if node_u in self.special:
            self.special[node_u].update({node_v: {"weight": weight}})
        else:
            self.special[node_u] = {node_v: {"weight": weight}}


class MCNodes:
    def __init__(self, size):
        self.size = size

    def __getitem__(self, node):
        raise NotImplementedError("Not implemented for this graph type")
        x, z = node
        if 0 <= x < self.size and 0 <= z < self.size:
            return {}
        raise KeyError(f"Node {node} not in graph")

    def __contains__(self, node):
        x, z = node
        return 0 <= x < self.size and 0 <= z < self.size

    def __iter__(self):
        raise NotImplementedError("Not implemented for this graph type")
        return iter([(0, 0), (0, 4), (4, 0), (4, 4)])

    def __len__(self):
        raise NotImplementedError("Not implemented for this graph type")
        return 4


class MCGraph(DiGraph):
    node_dict_factory = dict
    node_attr_dict_factory = dict  # Unused
    adjlist_outer_dict_factory = dict
    adjlist_inner_dict_factory = dict  # Unused
    edge_attr_dict_factory = dict  # Unused
    graph_attr_dict_factory = dict

    def __init__(self, incoming_graph_data=None, **attr):
        size = 5
        self.graph = self.graph_attr_dict_factory()  # dictionary for graph attributes
        self._node = MCNodes(size)  # dictionary for node attr
        # We store two adjacency lists:
        # the predecessors of node n are stored in the dict self._pred
        # the successors of node n are stored in the dict self._succ=self._adj
        self._adj = MCAdj(size)  # empty adjacency dict successor
        self._pred = MCAdj(size)  # predecessor
        # Note: self._succ = self._adj  # successor

        # attempt to load graph with data
        if incoming_graph_data is not None:
            convert.to_networkx_graph(incoming_graph_data, create_using=self)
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
        # if u not in self._succ:
        #     raise ValueError(f"{u} not a node")
        # if v not in self._succ:
        #     raise ValueError(f"{v} not a node")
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


G = MCGraph()
# G.add_node((1,2))
# G.add_nodes_from([2, 3])
#
G.add_edge((1,1), (4,0), weight=2)
# G.add_edge(2, 1)
#
# G.add_edges_from([(1, 3), (2, 3)])


nodes = [(0, 0), (0, 4), (4, 0), (4, 4)]
# path = tsp.traveling_salesman_problem(G, nodes=nodes)
p = bidirectional_dijkstra(G, (0, 0), (4, 4))
print(p)

# pos = nx.spring_layout(G)
# nx.draw(G, pos, with_labels=True, font_weight='bold')
#
# labels = nx.get_edge_attributes(G, 'weight')
# nx.draw_networkx_edge_labels(G, pos, edge_labels=labels)
#
# edges = [(path[n], path[n + 1]) for n in range(len(path) - 1)]
# nx.draw_networkx_edges(G, pos=pos, edgelist=edges, edge_color='r', width=5)
#
# plt.show()
