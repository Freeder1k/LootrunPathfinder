import json
from multiprocessing import Pool

import numpy as np
from ortools.constraint_solver import pywrapcp
from ortools.constraint_solver import routing_enums_pb2

from lootrun_pathfinder import util, distances
from lootrun_pathfinder.config import USE_CONCORDE


def _get_solution_ortools(manager, routing, solution):
    """Prints solution on console and returns it."""
    permutation = []
    index = routing.Start(0)
    plan_output = "Route:\n"
    route_distance = 0
    while not routing.IsEnd(index):
        plan_output += f" {manager.IndexToNode(index)} ->"
        permutation.append(manager.IndexToNode(index))
        previous_index = index
        index = solution.Value(routing.NextVar(index))
        route_distance += routing.GetArcCostForVehicle(previous_index, index, 0)
    plan_output += f" {manager.IndexToNode(index)}\n"
    permutation.append(manager.IndexToNode(index))
    plan_output += f"Route distance: {route_distance / 10} blocks\n"
    print(plan_output)
    return permutation


def solve_tsp_ortools(distance_matrix):
    # Create the routing index manager.
    manager = pywrapcp.RoutingIndexManager(
        len(distance_matrix), 1, 0
    )

    # Create Routing Model.
    routing = pywrapcp.RoutingModel(manager)

    def distance_callback(from_index, to_index):
        """Returns the distance between the two nodes."""
        # Convert from routing variable Index to distance matrix NodeIndex.
        from_node = manager.IndexToNode(from_index)
        to_node = manager.IndexToNode(to_index)
        return distance_matrix[from_node][to_node]

    transit_callback_index = routing.RegisterTransitCallback(distance_callback)

    # Define cost of each arc.
    routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)

    # Setting first solution heuristic.
    search_parameters = pywrapcp.DefaultRoutingSearchParameters()
    search_parameters.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.AUTOMATIC
    )
    search_parameters.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    search_parameters.time_limit.seconds = 10

    # Solve the problem.
    solution = routing.SolveWithParameters(search_parameters)

    # Print solution on console.
    if solution:
        return _get_solution_ortools(manager, routing, solution)
    else:
        return None


def solve_tsp_concorde(distance_matrix):
    from concorde.tsp import TSPSolver
    util.log("Running Concorde TSP solver")
    fname = 'lootrun_sym.tsp'
    solver = TSPSolver.from_tspfile(fname)
    solution = solver.solve(verbose=False)
    permutation = solution.tour
    permutation = permutation[0::2]
    permutation = np.append(permutation, 0)

    # reverse the permutation if needed
    n = len(permutation)
    len1 = sum([distance_matrix[permutation[i]][permutation[i + 1]] for i in range(n - 1)])
    len2 = sum([distance_matrix[permutation[i]][permutation[i - 1]] for i in range(1, n)])
    if len2 < len1:
        permutation = permutation[::-1]
    return permutation


def solve_tsp(distance_matrix):
    if USE_CONCORDE:
        return solve_tsp_concorde(distance_matrix)
    else:
        return solve_tsp_ortools(distance_matrix)


def read_sol(file, distmatrix):
    n1 = len(distmatrix)
    permutation = []
    with open(file) as f:
        n2 = int(f.readline()[:-1])
        lines = f.readlines()
        for line in lines:
            permutation = permutation + [int(x) for x in line[:-2].split()]
    if n1 != n2:
        del permutation[1::2]

    len1 = sum([distmatrix[permutation[i]][permutation[i + 1]] for i in range(-1, n1 - 1)])
    len2 = sum([distmatrix[permutation[i]][permutation[i - 1]] for i in range(n1)])
    if len2 < len1:
        permutation.reverse()

    return permutation
