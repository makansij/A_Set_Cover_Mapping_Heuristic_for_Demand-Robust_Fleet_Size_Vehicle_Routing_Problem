#!/usr/bin/env python
# coding: utf-8

# In[1]:

import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages') 

import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
import itertools
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import SparsePauliOp
from qiskit.quantum_info import PauliList
from qiskit.circuit import QuantumCircuit
from qiskit.circuit.library import PauliEvolutionGate
from qiskit.opflow import I, Z, X
from QAOA_MAEP_0_demand_graph import *
from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
import time
import networkx as nx
import numpy as np
from queue import Queue
import results_analysis_demand_graph
import argparse
import subprocess
import random
import functools
import os
try:
    import dimod
    import dwave_networkx 
    import networkx as nx
    from vrp_problem import VRPProblem
    from vrp_solution import VRPSolution
    from itertools import product
    import DWaveSolvers
except:
    pass

def read_weights_dict(graph):
    weight_file = 'G_'+graph+'.txt'
    with open(weight_file,'r') as file:
        lines = file.read().splitlines()
    weights_dict={}
    for line in lines:
        line=line.split(',')
        start=int(line[0])
        end=int(line[1])
        weight=int(line[2])
        weights_dict[(start,end)]=weight
    return weights_dict
        

### Demand Graphs 

#with open('G_200_2000_50_1_5_40_50.pickle', 'rb') as file:
#  G_200_2000_50_1_5_40_50=cloudpickle.load(file)
#
#with open('G_200_2000_50_1_5_10_500.pickle', 'rb') as file:
#  G_200_2000_50_1_5_10_500=cloudpickle.load(file)
#
#with open('G_200_2000_50_1_5_10_50.pickle', 'rb') as file:
#  G_200_2000_50_1_5_10_50=cloudpickle.load(file)
#
#with open('G_30_60_5_1_5_40_50.pickle', 'rb') as file:
#  G_30_60_5_1_5_40_50=cloudpickle.load(file)
#
#with open('G_30_60_5_1_5_10_500.pickle', 'rb') as file:
#  G_30_60_5_1_5_10_500=cloudpickle.load(file)
#
#with open('G_30_60_5_1_5_10_50.pickle', 'rb') as file:
#  G_30_60_5_1_5_10_50=cloudpickle.load(file)
#
#with open('G_100_2000_20_1_5_40_50.pickle', 'rb') as file:
#  G_100_2000_20_1_5_40_50=cloudpickle.load(file)
#
#with open('G_100_2000_20_1_5_10_500.pickle', 'rb') as file:
#  G_100_2000_20_1_5_10_500=cloudpickle.load(file)
#
#with open('G_100_2000_20_1_5_10_50.pickle', 'rb') as file:
#  G_100_2000_20_1_5_10_50=cloudpickle.load(file)
#
#with open('G_21_17_3_1_3_3_5.pickle', 'rb') as file:
#  G_21_17_3_1_3_3_5=cloudpickle.load(file)
#
#with open('G_21_17_3_1_2_2_3.pickle', 'rb') as file:
#  G_21_17_3_1_2_2_3=cloudpickle.load(file)
#
#with open('G_100_2000_20.pickle', 'rb') as file:
#  G_100_2000_20=cloudpickle.load(file)
#
#with open('G_100_2000_20_new.pickle', 'rb') as file:
#  G_100_2000_20_new=cloudpickle.load(file)
#
#with open('G_200_2000_50.pickle', 'rb') as file:
#  G_200_2000_50=cloudpickle.load(file)
#
#with open('G_30_60_5.pickle', 'rb') as file:
#  G_30_60_5=cloudpickle.load(file)
#
#with open('G_30_60_5_new.pickle', 'rb') as file:
#  G_30_60_5_new=cloudpickle.load(file)
#
#with open('G_20_60_5.pickle', 'rb') as file:
#  G_20_60_5=cloudpickle.load(file)
#
#with open('G_imbalanced.pickle', 'rb') as file:
#  G_imbalanced=cloudpickle.load(file)
#with open('G_imbalanced_2.pickle', 'rb') as file:
#  G_imbalanced_2=cloudpickle.load(file)
#with open('G_imbalanced_3.pickle', 'rb') as file:
#  G_imbalanced_3=cloudpickle.load(file)
#
#with open('G_imbalanced_4.pickle', 'rb') as file:
#  G_imbalanced_4=cloudpickle.load(file)
#
#### graph test
#G_test = nx.DiGraph()
#G_test.add_edges_from([(0,1),(1,2),(2,0), (0,2), (2,3), (3,0), (4,3)])
#G_test.edge_list = list(G_test.edges)
#G_test.complete_graph_arcs = list(itertools.permutations(list(G_test.nodes), 2)) 
#G_test.weights_dict = {(0,1):3, (1,2):1, (2,0):2,(0,2):1, (2,3):1, (3,0):1, (4,3):4}
#G_test.m = 2
#
#### graph cycle
#G_cycle = nx.DiGraph()
#G_cycle.add_edges_from([(0,1),(1,2),(2,0)])
#G_cycle.edge_list = list(G_cycle.edges)
#G_cycle.complete_graph_arcs = list(itertools.permutations(list(G_cycle.nodes), 2)) 
#G_cycle.weights_dict = {(0,1):3, (1,2):1, (2,0):2}
#G_cycle.m = 1 
#
#
#### graph realistic
#G_realistic = nx.DiGraph()
#G_realistic.add_edges_from([(24, 26), (24, 20), (2, 16), (16, 9), (16, 3), (32, 31), (31, 21), (31, 6), (25, 19), (25, 0), (19, 6), (19, 18), (30, 22), (30, 6), (30, 28), (22, 27), (13, 32), (13, 18), (8, 18), (8, 6), (9, 28), (4, 21), (4, 12), (20, 13), (20, 32), (28, 5), (0, 5), (15, 20), (15, 18), (14, 15), (7, 21)])
#G_realistic.edge_list = list(G_realistic.edges)
#G_realistic.complete_graph_arcs = list(itertools.permutations(list(G_realistic.nodes), 2)) 
#G_realistic.weights_dict = read_weights_dict('realistic')
## overwrite the weight with "1" for all demand arcs
#G_realistic.m = 8 
#
#### graph 32_16_1_non_homo
#G_32_16_1_non_homo = nx.DiGraph()
#G_32_16_1_non_homo.add_edges_from([(0,1), (2,3), (4,5), (6,7), (8,9),(10,11),(12,13),(14,15), (16,17), (18,19), (20,21), (22, 23), (24,25), (26, 27), (28, 29), (30, 31)])
#G_32_16_1_non_homo.edge_list = list(G_32_16_1_non_homo.edges)
#G_32_16_1_non_homo.complete_graph_arcs = list(itertools.permutations(list(G_32_16_1_non_homo.nodes), 2)) 
#G_32_16_1_non_homo.weights_dict = read_weights_dict('32_16_1_non_homo')
## overwrite the weight with "1" for all demand arcs
#G_32_16_1_non_homo.m = 1 
#
#### graph 16_8_1_pairs
#G_16_8_1_pairs = nx.DiGraph()
#G_16_8_1_pairs.add_edges_from([(0,1), (1,2), (3,4),(4,5), (6,7), (7,8), (9,10),(10,11)])
#G_16_8_1_pairs.edge_list = list(G_16_8_1_pairs.edges)
#G_16_8_1_pairs.complete_graph_arcs = list(itertools.permutations(list(G_16_8_1_pairs.nodes), 2)) 
#G_16_8_1_pairs.weights_dict = read_weights_dict('16_8_1_pairs')
## overwrite the weight with "1" for all demand arcs
#G_16_8_1_pairs.m = 1 
#
#### graph 16_8_1_non_homo
#G_16_8_1_non_homo = nx.DiGraph()
#G_16_8_1_non_homo.add_edges_from([(0,1), (2,3), (4,5), (6,7), (8,9),(10,11),(12,13),(14,15)])
#G_16_8_1_non_homo.edge_list = list(G_16_8_1_non_homo.edges)
#G_16_8_1_non_homo.complete_graph_arcs = list(itertools.permutations(list(G_16_8_1_non_homo.nodes), 2))
#G_16_8_1_non_homo.weights_dict = read_weights_dict('16_8_1_non_homo')
## overwrite the weight with "1" for all demand arcs
#G_16_8_1_non_homo.m = 1
#
#
#### graph 4_2_1
#G_4_2_1 = nx.DiGraph()
#G_4_2_1.add_edges_from([(0,1), (2,3)])
#G_4_2_1.edge_list = list(G_4_2_1.edges)
#G_4_2_1.complete_graph_arcs=[(1,2),(1,3), (0,3),(0,2),(3,1),(2,1),(3,0)]
#G_4_2_1.weights_dict = dict(zip(G_4_2_1.complete_graph_arcs, [3,4,3,4, 5,2,23,6,90,4]))
#G_4_2_1.m = 1 
#
#### graph 6_3_1
#G_6_3_1 = nx.DiGraph()
#G_6_3_1.add_edges_from([(0,1), (2,3), (4,5)])                                                 
#G_6_3_1.edge_list = list(G_6_3_1.edges)
#G_6_3_1.complete_graph_arcs=[(1,2),(1,4),(3,0),(3,4),(5,2),(5,0)]              
#G_6_3_1.weights = [1,2,3,4,5,6]
#G_6_3_1.weights_dict = dict(zip(G_6_3_1.complete_graph_arcs, G_6_3_1.weights))                
#G_6_3_1.m = 1 
#
#### graph 8_4_1
#G_8_4_1 = nx.DiGraph()
#G_8_4_1.add_edges_from([(0,1), (2,3), (4,5), (6,7)])
#G_8_4_1.edge_list = list(G_8_4_1.edges)
#G_8_4_1.complete_graph_arcs = list(itertools.permutations(list(G_8_4_1.nodes), 2))
#G_8_4_1.weights = [2 for p in range(0, len(G_8_4_1.complete_graph_arcs))]
#G_8_4_1.weights_dict = dict(zip(G_8_4_1.complete_graph_arcs, G_8_4_1.weights))
#G_8_4_1.m = 1
#
#### graph 8_4_1_non_homo
#G_8_4_1_non_homo = nx.DiGraph()
#G_8_4_1_non_homo.add_edges_from([(0,1), (2,3), (4,5), (6,7)])
#G_8_4_1_non_homo.edge_list = list(G_8_4_1_non_homo.edges)
#G_8_4_1_non_homo.complete_graph_arcs = list(itertools.permutations(list(G_8_4_1_non_homo.nodes), 2))
#G_8_4_1_non_homo.weights_dict = read_weights_dict('8_4_1_non_homo')
#G_8_4_1_non_homo.m = 1
#
#### graph 8_4_2_non_homo
#G_8_4_2_non_homo = nx.DiGraph()
#G_8_4_2_non_homo.add_edges_from([(0,1), (2,3), (4,5), (6,7)])
#G_8_4_2_non_homo.edge_list = list(G_8_4_2_non_homo.edges)
#G_8_4_2_non_homo.complete_graph_arcs = list(itertools.permutations(list(G_8_4_2_non_homo.nodes), 2))
#G_8_4_2_non_homo.weights_dict = read_weights_dict('8_4_2_non_homo')
#G_8_4_2_non_homo.m = 2
#
#### graph 3_4_1
#G_3_4_1 = nx.DiGraph()
#G_3_4_1.add_nodes_from([0,1,2])
#G_3_4_1.add_edges_from([(0,1),(1,2),(0,2),(2,0)])
#G_3_4_1.origin_destination_tuples=[(0,2)]
#G_3_4_1.m=1
#
#### graph 4_6_1
## ### Set up graph
#G_4_6_1 = nx.DiGraph()                                                 
#G_4_6_1.add_nodes_from([0,1,2,3])                                    
#G_4_6_1.add_edges_from([(0,1),(1,2),(2,3),(3,0),(0,2),(2,0)])
#G_4_6_1.origin_destination_tuples=[(0,0)]
#G_4_6_1.m=1
#
#### graph 4_6_2
#G_4_6_2 = nx.DiGraph()                                                 
#G_4_6_2.add_nodes_from([0,1,2,3])                                    
#G_4_6_2.add_edges_from([(0,1),(1,2),(2,3),(3,0),(0,2),(2,0)])        
#G_4_6_2.origin_destination_tuples=[(0,0),(0,0)]
#G_4_6_2.m = 2

def run_tsp(subgraph_agent_j, classical=False):
    if len(subgraph_agent_j.nodes) <= 2:
      agent_solutions_dict = get_trivial_solution(subgraph_agent_j)
      route = agent_solutions_dict['route']
      path = results_analysis_demand_graph.get_path_from_perm(route)
      # get route_cost
      route_cost = results_analysis_demand_graph.get_path_cost(subgraph_agent_j, path)

      # get subgraph_nodes_cost
      subgraph_nodes_cost = 0 
      for node in subgraph_agent_j.nodes:
          subgraph_nodes_cost += subgraph_agent_j.nodes[node]['subgraph_weight']
    else:
      if classical:
        G = subgraph_agent_j
        route = solve_tsp(G)
 
      else:
        G = subgraph_agent_j
        solver_type = 'qpu'
        sampler = DWaveSolvers.get_solver(solver_type)
        route = dwave_networkx.traveling_salesperson(G, sampler=sampler, start=None)
      path = results_analysis_demand_graph.get_path_from_perm(route)
      # get cost of the route in subgraph_agent_j
      route_cost = results_analysis_demand_graph.get_path_cost(subgraph_agent_j, path)
      # get cost of the nodes
      subgraph_nodes_cost = compute_subgraph_nodes_cost(subgraph_agent_j)
    return route, route_cost, subgraph_nodes_cost


def run_capacity_restriction_algorithm(G, redoversized=True, assignment=False, capacitated=False, uniform_subpaths=False):
    if assignment and capacitated:
      print('cannot have  assignment = ', assignment, ' and capacitated = ', capacitated)
    start_preproc_time = time.time()
    converged = False
    solutions_dict = {}
    agents = list(range(G.m))
    # threshold = 30
    maxiter = 30
    c, r = get_parameters(G, redoversized, assignment, capacitated)
    if uniform_subpaths:
      reduced_graph = G
    else:
      reduced_graph = get_reduced_graph(G)

    # 0.5) Check for len(reduced_graph.nodes) < m:
    if len(reduced_graph.nodes) <= G.m:
      print(' fewer nodes in reduced graph than agents !!! ' )
      reduced_graph = reduce_oversized_demand_subpath_num_agents(reduced_graph, G)

    # 1) Identify "m" cores
    reduced_graph, core_tuples, non_core_tuples = get_cores(reduced_graph, G.m)
    n_X = len(non_core_tuples)
    n_C = len(core_tuples)

    # 2) Get worst case distances to each core
    D = get_distances(reduced_graph, core_tuples, non_core_tuples, G)
    D_array = D.to_numpy()

    # initially start the size_min and size_max somewhere near the (number of nodes)/(num agents)
    num_non_core_nodes = len(list(non_core_tuples))
    avg_num_nodes = num_non_core_nodes/G.m
    size_min = np.round([0]*G.m)
    size_max, task_sizes = get_initial_values(G, assignment, capacitated, non_core_tuples, core_tuples, D, reduced_graph)
    if capacitated:
        reduced_graph = get_initial_clusters(non_core_tuples, core_tuples, D, reduced_graph)
        curr_sizes = get_curr_sizes(reduced_graph, core_tuples)
    i = 0
    best_solutions_dict = {}
    min_max_agent_cost = np.inf
    end_preproc_time = time.time()
    elapsed_preproc_time = end_preproc_time - start_preproc_time
    running_time = 0 
    timeout = time.time()
    max_time = 21600 # 21600 seconds is 6 hours 
    while not converged:
        start_time_before_tsp = time.time()
        # 3) Solve assignment problem
        if assignment:
            # re-compute reduced graph since non cores might have changed
            reduced_graph, core_tuples, non_core_tuples = QAOA_MAEP_0_demand_graph.get_cores(reduced_graph, G.m)
            D = get_distances(reduced_graph, core_tuples, non_core_tuples, G)
            D_array = D.to_numpy()

            costs = D_array.transpose()
            num_workers = np.shape(D)[1]
            num_tasks = np.shape(D)[0]
            # task sizes are "weight" of the item/task
            task_sizes = [atuple[1]['subgraph_weight'] for atuple in non_core_tuples]
            assignment_start = time.time()
            print('starting to solve assignment problem...')
            x,solver = solve_assignment_problem(costs, num_workers, num_tasks, task_sizes, size_max)
            print('solving assignment took ', time.time()-assignment_start, ' seconds')
            reduced_graph = add_agent_assignments_assignment_problem(reduced_graph, solver, x, G, agents, non_core_tuples, core_tuples)
        elif capacitated:
            print('solving capacitated...')
            # re-compute reduced graph since non cores might have changed in redoversized
            reduced_graph, core_tuples, non_core_tuples = QAOA_MAEP_0_demand_graph.get_cores(reduced_graph, G.m)
            D = get_distances(reduced_graph, core_tuples, non_core_tuples, G)
            D_array = D.to_numpy()
            # get curr_sizes
            curr_sizes = get_curr_sizes(reduced_graph, core_tuples)
            # solve_clustering
            if i==0:
                pass # clustering already solved by "get_initial_clusters"
            else:
                reduced_graph = solve_clustering(non_core_tuples, core_tuples, D, size_max, reduced_graph, solutions_dict, G)
        else:
            edges, costs, capacities, supplies, n_C, n_X = minimum_cost_flow_problem_graph_jm(n_X, n_C, D_array, size_min, size_max)
            labels = solve_min_cost_flow_graph(edges, costs, capacities, supplies, n_C, n_X)
            reduced_graph = add_agent_assignments(reduced_graph, labels, graph, agents, non_core_tuples, core_tuples)

        # 4) Solve TSP for each agent
        solutions_dict={}
        elapsed_time_before_tsp = time.time() - start_time_before_tsp
        max_agent_tsp_time = 0
        print('starting tsp for all agents...')
        for agent_ix in agents:
            print('    running tsp for agent ', agent_ix)
            start_agent_tsp_time = time.time()
            subgraph_nodes = [ix for ix in list(reduced_graph.nodes) if reduced_graph.nodes[ix]['agent_assigned']==agent_ix]
            subgraph_agent_j = nx.induced_subgraph(reduced_graph, subgraph_nodes)
            classical = True
            route, route_cost, subgraph_nodes_cost = run_tsp(subgraph_agent_j, classical)
            solutions_dict[agent_ix] = {}
            solutions_dict[agent_ix]['route'] = route 
            solutions_dict[agent_ix]['route_cost'] = route_cost 
            solutions_dict[agent_ix]['agent_arcs_cost'] = subgraph_nodes_cost 
            solutions_dict[agent_ix]['total_cost'] = route_cost + subgraph_nodes_cost

            elapsed_agent_tsp_time= time.time() - start_agent_tsp_time
            if elapsed_agent_tsp_time> max_agent_tsp_time:
              max_agent_tsp_time = elapsed_agent_tsp_time

        start_time_after_tsp = time.time()

        agent_ix_max_cost, agent_max_cost, agent_ix_min_cost, agent_min_cost = get_agent_ix_max_agent_ix_min_indices(solutions_dict)

        print('iter='+str(i)+', max_difference = ', agent_max_cost - agent_min_cost)
        print('and relative difference is : \n (agent_max_cost - agent_min_cost)/agent_max_cost = ', float(agent_max_cost - agent_min_cost)/float(agent_max_cost))
        print('and max agent cost is : \n agent_max_cost', float(agent_max_cost))
        print('solutions dict is ', solutions_dict)

        if agent_max_cost < min_max_agent_cost:
            best_solutions_dict = solutions_dict
            min_max_agent_cost = agent_max_cost

        if float(agent_max_cost - agent_min_cost)/float(agent_max_cost) <= r:
            print('Threshold reached: \n (agent_max_cost - agent_min_cost)/agent_max_cost = ', float(agent_max_cost - agent_min_cost)/float(agent_max_cost))
            converged = True
        elif i > maxiter:
            converged = True
        else:
            # rebalance
            if capacitated:
                size_min, size_max = rebalance_capacitated(solutions_dict, size_min, size_max, agent_ix_max_cost, agent_ix_min_cost, reduced_graph, c, r)
            else:
                size_min, size_max = rebalance(solutions_dict, size_min, size_max, agent_ix_max_cost, agent_ix_min_cost, reduced_graph, c, r, assignment)
        if redoversized:
            # check for over-sized demand subpath
            reduced_graph = reduce_oversized_demand_subpath(solutions_dict, agent_ix_max_cost, reduced_graph, G)
        i += 1
        elapsed_time_after_tsp = time.time() - start_time_after_tsp
        running_time = running_time + elapsed_time_before_tsp + max_agent_tsp_time + elapsed_time_after_tsp
        curr_time = time.time()
        if (curr_time - timeout) > max_time:
            print(' max_time was exceeded:  ', curr_time)
            converged = True
    total_time = elapsed_preproc_time + running_time
    best_solutions_dict['elapsed_time'] = total_time
    best_solutions_dict['elapsed_preproc_time'] = elapsed_preproc_time
    agent_ix_max_cost, agent_max_cost, agent_ix_min_cost, agent_min_cost = get_agent_ix_max_agent_ix_min_indices(best_solutions_dict)
    print('best solution found has objective value of ', agent_max_cost)
    print('and elapsed time was  ', total_time)
    print('This solution is for parameters ', ' assignment =', assignment, ' redoversized = ', redoversized, '  capacitated = ', capacitated)
    return best_solutions_dict

def run_capacity_restriction_algorithm_dwave(G, redoversized=True, assignment=False, capacitated=False, uniform_subpaths=False):
    print('solving using Dwave')
    if assignment and capacitated:
      print('cannot have  assignment = ', assignment, ' and capacitated = ', capacitated)
    start_preproc_time = time.time()
    converged = False
    solutions_dict = {}
    agents = list(range(G.m))
    # threshold = 30
    maxiter = 30
    c, r = get_parameters(G, redoversized, assignment, capacitated)
    if uniform_subpaths:
      reduced_graph = G
    else:
      reduced_graph = get_reduced_graph(G)

    # 0.5) Check for len(reduced_graph.nodes) < m:
    if len(reduced_graph.nodes) <= G.m:
      print(' fewer nodes in reduced graph than agents !!! ' )
      reduced_graph = reduce_oversized_demand_subpath_num_agents(reduced_graph, G)

    # 1) Identify "m" cores
    reduced_graph, core_tuples, non_core_tuples = get_cores(reduced_graph, G.m)
    n_X = len(non_core_tuples)
    n_C = len(core_tuples)

    # 2) Get worst case distances to each core
    D = get_distances(reduced_graph, core_tuples, non_core_tuples, G)
    D_array = D.to_numpy()

    # initially start the size_min and size_max somewhere near the (number of nodes)/(num agents)
    num_non_core_nodes = len(list(non_core_tuples))
    avg_num_nodes = num_non_core_nodes/G.m
    size_min = np.round([0]*G.m)
    size_max, task_sizes = get_initial_values(G, assignment, capacitated, non_core_tuples, core_tuples, D, reduced_graph)
    if capacitated:
        reduced_graph = get_initial_clusters(non_core_tuples, core_tuples, D, reduced_graph)
        curr_sizes = get_curr_sizes(reduced_graph, core_tuples)
    i = 0
    best_solutions_dict = {}
    min_max_agent_cost = np.inf
    end_preproc_time = time.time()
    elapsed_preproc_time = end_preproc_time - start_preproc_time
    running_time = 0 
    timeout = time.time()
    max_time = 21600 # 21600 seconds is 6 hours 
    while not converged:
        start_time_before_tsp = time.time()
        # 3) Solve assignment problem
        if assignment:
            # re-compute reduced graph since non cores might have changed
            reduced_graph, core_tuples, non_core_tuples = QAOA_MAEP_0_demand_graph.get_cores(reduced_graph, G.m)
            D = get_distances(reduced_graph, core_tuples, non_core_tuples, G)
            D_array = D.to_numpy()

            costs = D_array.transpose()
            num_workers = np.shape(D)[1]
            num_tasks = np.shape(D)[0]
            # task sizes are "weight" of the item/task
            task_sizes = [atuple[1]['subgraph_weight'] for atuple in non_core_tuples]
            assignment_start = time.time()
            print('starting to solve assignment problem on dwave...')
            x,solver = solve_assignment_problem(costs, num_workers, num_tasks, task_sizes, size_max)
            print('solving assignment took ', time.time()-assignment_start, ' seconds')
            reduced_graph = add_agent_assignments_assignment_problem(reduced_graph, solver, x, G, agents, non_core_tuples, core_tuples)
        elif capacitated:
            print('solving capacitated...')
            # re-compute reduced graph since non cores might have changed in redoversized
            reduced_graph, core_tuples, non_core_tuples = QAOA_MAEP_0_demand_graph.get_cores(reduced_graph, G.m)
            D = get_distances(reduced_graph, core_tuples, non_core_tuples, G)
            D_array = D.to_numpy()
            # get curr_sizes
            curr_sizes = get_curr_sizes(reduced_graph, core_tuples)
            # solve_clustering
            if i==0:
                pass # clustering already solved by "get_initial_clusters"
            else:
                reduced_graph = solve_clustering(non_core_tuples, core_tuples, D, size_max, reduced_graph, curr_sizes, solutions_dict, c)
        else:
            edges, costs, capacities, supplies, n_C, n_X = minimum_cost_flow_problem_graph_jm(n_X, n_C, D_array, size_min, size_max)
            labels = solve_min_cost_flow_graph(edges, costs, capacities, supplies, n_C, n_X)
            reduced_graph = add_agent_assignments(reduced_graph, labels, graph, agents, non_core_tuples, core_tuples)

        # 4) Solve TSP for each agent
        solutions_dict={}
        elapsed_time_before_tsp = time.time() - start_time_before_tsp
        max_agent_tsp_time = 0
        print('starting tsp for all agents...')
        for agent_ix in agents:
            print('    running tsp for agent ', agent_ix)
            start_agent_tsp_time = time.time()
            subgraph_nodes = [ix for ix in list(reduced_graph.nodes) if reduced_graph.nodes[ix]['agent_assigned']==agent_ix]
            subgraph_agent_j = nx.induced_subgraph(reduced_graph, subgraph_nodes)
            classical = True
            route, route_cost, subgraph_nodes_cost = run_tsp(subgraph_agent_j, classical)
            solutions_dict[agent_ix] = {}
            solutions_dict[agent_ix]['route'] = route 
            solutions_dict[agent_ix]['route_cost'] = route_cost 
            solutions_dict[agent_ix]['agent_arcs_cost'] = subgraph_nodes_cost 
            solutions_dict[agent_ix]['total_cost'] = route_cost + subgraph_nodes_cost

            elapsed_agent_tsp_time= time.time() - start_agent_tsp_time
            if elapsed_agent_tsp_time> max_agent_tsp_time:
              max_agent_tsp_time = elapsed_agent_tsp_time

        start_time_after_tsp = time.time()

        agent_ix_max_cost, agent_max_cost, agent_ix_min_cost, agent_min_cost = get_agent_ix_max_agent_ix_min_indices(solutions_dict)

        print('iter='+str(i)+', max_difference = ', agent_max_cost - agent_min_cost)
        print('and relative difference is : \n (agent_max_cost - agent_min_cost)/agent_max_cost = ', float(agent_max_cost - agent_min_cost)/float(agent_max_cost))
        print('and max agent cost is : \n agent_max_cost', float(agent_max_cost))
        print('solutions dict is ', solutions_dict)

        if agent_max_cost < min_max_agent_cost:
            best_solutions_dict = solutions_dict
            min_max_agent_cost = agent_max_cost

        if float(agent_max_cost - agent_min_cost)/float(agent_max_cost) <= r:
            print('Threshold reached: \n (agent_max_cost - agent_min_cost)/agent_max_cost = ', float(agent_max_cost - agent_min_cost)/float(agent_max_cost))
            converged = True
        elif i > maxiter:
            converged = True
        else:
            # rebalance
            if capacitated:
                size_min, size_max = rebalance_capacitated(solutions_dict, size_min, size_max, agent_ix_max_cost, agent_ix_min_cost, reduced_graph, c, r)
            else:
                size_min, size_max = rebalance(solutions_dict, size_min, size_max, agent_ix_max_cost, agent_ix_min_cost, reduced_graph, c, r, assignment)
        if redoversized:
            # check for over-sized demand subpath
            reduced_graph = reduce_oversized_demand_subpath(solutions_dict, agent_ix_max_cost, reduced_graph, G)
        i += 1
        elapsed_time_after_tsp = time.time() - start_time_after_tsp
        running_time = running_time + elapsed_time_before_tsp + max_agent_tsp_time + elapsed_time_after_tsp
        curr_time = time.time()
        if (curr_time - timeout) > max_time:
            print(' max_time was exceeded:  ', curr_time)
            converged = True
    total_time = elapsed_preproc_time + running_time
    best_solutions_dict['elapsed_time'] = total_time
    best_solutions_dict['elapsed_preproc_time'] = elapsed_preproc_time
    agent_ix_max_cost, agent_max_cost, agent_ix_min_cost, agent_min_cost = get_agent_ix_max_agent_ix_min_indices(best_solutions_dict)
    print('best solution found has objective value of ', agent_max_cost)
    print('and elapsed time was  ', total_time)
    print('This solution is for parameters ', ' assignment =', assignment, ' redoversized = ', redoversized, '  capacitated = ', capacitated)
    return best_solutions_dict

def create_solutions_dict(agent_route_costs):
    return agent_route_costs

def multi_max_cut_algorithm(G_str, worst_case=False, tsp=False):
    start, elapsed_preproc_time, subgraphs, subgraph_costs_dict = get_subgraphs(G_str, worst_case, tsp)

    # if worst_case==True then before running TSP, we need to get the subgraphs of the regularreduced graph.
    if worst_case:
      worst_case_subgraphs={}
      reduced_graph = QAOA_MAEP_0_demand_graph.get_reduced_graph(G_str)
      for atuple in subgraphs.items():  
        agent_ix = atuple[0]
        subgraph = atuple[1]
        subgraph_agent_j = nx.induced_subgraph(reduced_graph, list(subgraph.nodes))
        worst_case_subgraphs[agent_ix] = subgraph_agent_j
      subgraphs = worst_case_subgraphs
    solutions_dict = {}
    graph = eval('G_'+G_str)
    agents = range(graph.m)
    # run TSP for each agent
    for agent_ix in agents:
        subgraph_agent_ix = subgraphs[agent_ix]
        if list(subgraph_agent_ix.nodes)==[]:
          print('agent_ix = ', agent_ix, ' has 0 nodes ')
        route, route_cost, subgraph_nodes_cost = run_tsp(subgraphs[agent_ix])
        solutions_dict[agent_ix] = {}
        solutions_dict[agent_ix]['route'] = route 
        solutions_dict[agent_ix]['route_cost'] = route_cost 
        solutions_dict[agent_ix]['agent_arcs_cost'] = subgraph_nodes_cost 
        solutions_dict[agent_ix]['total_cost'] = route_cost + subgraph_nodes_cost

    end = time.time()
    solutions_dict['elapsed_time'] = end - start
    solutions_dict['elapsed_preproc_time'] = elapsed_preproc_time

    return solutions_dict

def get_subgraphs(G_str, worst_case=False, tsp=False):
    graph = eval('G_'+G_str) 
    converged = False
    subgraph_costs_dict = {}
    agents = list(range(graph.m))
    # 0) Get reduced graph of entire demand graph
    start_preproc_time = time.time()
    reduced_graph = QAOA_MAEP_0_demand_graph.get_reduced_graph(G_str)
    if worst_case:
        # for each pair of nodes in reduced graph, get worst case distances
        reduced_graph = QAOA_MAEP_0_demand_graph.get_worst_case_graph(reduced_graph, G_str)
    end_preproc_time = time.time()
    elapsed_preproc_time = end_preproc_time - start_preproc_time
    solver_type = 'qpu'
    sampler = DWaveSolvers.get_solver(solver_type)

    start = time.time()
    ix=0
    if graph.m==1:
        converged=True
        subgraphs = {0:reduced_graph}
    else:
        subgraphs = {}
        curr_subgraph = reduced_graph
        subgraph_ix_max_cost = 0 
    while not converged:
        S = dwave_networkx.algorithms.max_cut.weighted_maximum_cut(curr_subgraph, sampler)
        # 2) Create 2 new subgraphs from the resulting nodes
        subgraph_1 = nx.induced_subgraph(reduced_graph, S)
        N = set(curr_subgraph.nodes)
        T = N.difference(S)
        subgraph_2 = nx.induced_subgraph(reduced_graph, T)

        subgraphs[subgraph_ix_max_cost] = subgraph_1
        subgraphs[ix+1] = subgraph_2
        subgraph_costs_dict[subgraph_ix_max_cost] = compute_subgraph_nodes_cost(subgraph_1)
        subgraph_costs_dict[ix+1] = compute_subgraph_nodes_cost(subgraph_2)
        ix += 1

        if len(subgraphs) >= len(agents):
            converged = True
            break

        # Find max subgraph_nodes cost over all subgraphs. Set as new curr_subgraph.
        subgraph_ix_max_cost = max(subgraph_costs_dict, key=subgraph_costs_dict.get)
        print(' max subgraph nodes cost so far is ', subgraph_costs_dict[subgraph_ix_max_cost], ' for agent ', str(ix))
        curr_subgraph = subgraphs[subgraph_ix_max_cost]
    return start, elapsed_preproc_time, subgraphs, subgraph_costs_dict

if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 main_maep_demand_graph.py  --graph 3_4_1 --warm_start --penalty 10 --p 1'
    parser = argparse.ArgumentParser(description='run maep vehicle routing.')
    parser.add_argument('--graph', type=str, default='', help='which graph? ')
    parser.add_argument('--warm_start', action=argparse.BooleanOptionalAction)
    parser.add_argument('--penalty', type=int, default=1, help='penalty ')
    parser.add_argument('--p', type=int, default=1, help=' circuit depth ')
    parser.add_argument('--grid', action=argparse.BooleanOptionalAction)
    parser.add_argument('--vertex_based', action=argparse.BooleanOptionalAction)
    parser.add_argument('--optimizer', type=str, default='NELDER_MEAD', help='which optimizer? ')
    parser.add_argument('--relaxed', action=argparse.BooleanOptionalAction)
    parser.add_argument('--alpha', type=float, default=1.0, help='alpha ')
    parser.add_argument('--xy_mixer', action=argparse.BooleanOptionalAction)
    parser.add_argument('--dwave', action=argparse.BooleanOptionalAction)
    parser.add_argument('--capacity_restriction', default=False, action=argparse.BooleanOptionalAction)
    parser.add_argument('--multi_max_cut', default=False, action=argparse.BooleanOptionalAction)
    parser.add_argument('--worst_case', default=False, action=argparse.BooleanOptionalAction)
    parser.add_argument('--assignment', default=False, action=argparse.BooleanOptionalAction)
    parser.add_argument('--redoversized', default=True, action=argparse.BooleanOptionalAction)
    parser.add_argument('--capacitated', default=False, action=argparse.BooleanOptionalAction)
    parser.add_argument('--pickled', default=False, action=argparse.BooleanOptionalAction)
    parser.add_argument('--uniform_subpaths', default=False, action=argparse.BooleanOptionalAction)
    parser.add_argument('--brute_force', default=False, action=argparse.BooleanOptionalAction)
   
    args = parser.parse_args()
    warm_start = args.warm_start
    penalty = args.penalty
    graph = args.graph
    p = args.p
    grid = args.grid
    vertex_based_flag = args.vertex_based
    optimizer = args.optimizer
    relaxed = args.relaxed
    alpha = args.alpha
    xy_mixer = args.xy_mixer
    dwave = args.dwave
    capacity_restriction = args.capacity_restriction
    multi_max_cut = args.multi_max_cut
    worst_case = args.worst_case
    assignment = args.assignment
    redoversized = args.redoversized
    capacitated = args.capacitated
    pickled = args.pickled
    uniform_subpaths = args.uniform_subpaths
    brute_force = args.brute_force

    assert(not all([warm_start, relaxed]))
    assert(not all([brute_force, capacity_restriction]))

    
    # create graph 
    if uniform_subpaths and not pickled:
      raise('error, cannot have uniform_subpaths and not pickled')
    if pickled:
      with open('G_'+graph+'.pickle', 'rb') as file:
        G = cloudpickle.load(file)
    else:
      V,E,m,a,b,a_v,b_v = [int(x) for x in graph.split('_')]
      print('creating graph with parameters V,E,m,a,b,a_v,b_v ', V,E,m,a,b,a_v,b_v)
      G = get_new_graph(V,E,m,a,b,a_v,b_v)

    # Add attributes to G
    G.warm_start = warm_start
    G.penalty = penalty
    G.p = p
    if capacity_restriction:
      pass
    else:
      assigned_arcs = assign_arcs(G)

    # network_name=str(len(G.nodes))+'_'+str(len(G.edges))+'_'+str(G.m)
    network_name = str(graph)
    directory = 'demand_graph_'+network_name+'/'
    ##### Create directory if doesn't exist
    if not os.path.isdir(directory):
        os.mkdir(directory)

    if dwave:
        try:
            import dimod
            import dwave_networkx 
            import networkx as nx
            from vrp_problem import VRPProblem
            from vrp_solution import VRPSolution
            from itertools import product
            import DWaveSolvers
        except:
            pass
        import pdb
        pdb.set_trace()
        if brute_force==True:
          params = [int(x) for x in graph.split('_')]
          file_name = directory+'true_min_'+str(graph)+'.pickle' 
          if os.path.exists(file_name):
            with open(file_name, 'rb') as file_:
              true_min = cloudpickle.load(file_)
          else:
            with open('G_'+str(graph)+'.pickle', 'rb') as file_:
              G = cloudpickle.load(file_)
            partition_objective_values, partition_paths = run_brute_force(G)
            true_min = min(partition_objective_values)
            min_index = partition_objective_values.index(true_min)
            with open(file_name, 'wb') as file_:
              cloudpickle.dump(true_min, file_)
          solutions_dict = true_min
          exit() 
        if capacity_restriction==True:
          params = [int(x) for x in graph.split('_')]
          if len(params)==7:
            V,E,m,a,b,a_v,b_v = params
            if pickled:
              network_name=str(graph)
              directory = 'demand_graph_'+network_name+'/'
              for sample in range(10): 
                print('running sample ', sample)
                with open('G_'+str(graph)+'_'+str(sample)+'.pickle', 'rb') as file_:
                  G=cloudpickle.load(file_)
                solutions_dict = run_capacity_restriction_algorithm(G, redoversized=redoversized, assignment=assignment, capacitated=capacitated, uniform_subpaths=uniform_subpaths)
                with open(directory+'solutions_dict_capacity_restriction='+str(capacity_restriction)+'_multi_max_cut='+str(multi_max_cut)+'_worst_case='+str(worst_case)+'_assignment='+str(assignment)+'_redoversized='+str(redoversized)+'_capacitated='+str(capacitated)+'_sample='+str(sample)+'.pickle', 'wb') as file_:
                  cloudpickle.dump(solutions_dict, file_)

          if len(params)==8:
            V,E,m,a,b,a_v,b_v,sample = params
            if pickled: 
              graph = '_'.join([str(x) for x in params[:-1]]) 
              network_name = str(graph)
              directory = 'demand_graph_'+network_name+'/'
              with open('G_'+str(graph)+'_'+str(sample)+'.pickle', 'rb') as file_:
                G=cloudpickle.load(file_)
              solutions_dict = run_capacity_restriction_algorithm(G, redoversized=redoversized, assignment=assignment, capacitated=capacitated, uniform_subpaths=uniform_subpaths)
              with open(directory+'solutions_dict_capacity_restriction='+str(capacity_restriction)+'_multi_max_cut='+str(multi_max_cut)+'_worst_case='+str(worst_case)+'_assignment='+str(assignment)+'_redoversized='+str(redoversized)+'_capacitated='+str(capacitated)+'_sample='+str(sample)+'.pickle', 'wb') as file_:
                cloudpickle.dump(solutions_dict, file_)

            
        elif multi_max_cut==True:
          print('running multi_max_cut with worst_case=', str(worst_case))
          solutions_dict = multi_max_cut_algorithm(graph, worst_case)
        elif all([not capacity_restriction, not multi_max_cut, worst_case]):
          raise ValueError('cannot have worst_case=True, with capacity_restriction and multi_max_cut False')
        else:
          print('running reduced graph v1')
          solutions_dict={}
          total_start = time.time() 
          for agent_ix in range(G.m):
              # save pre-processing time and time it
              start_preproc_time = time.time()
              agent_arcs = assigned_arcs[agent_ix]
              subgraph_agent_j = get_subgraph_agent_j(graph, agent_arcs, False, 0)
  
              with open(directory+'assigned_arcs_agent_ix='+str(agent_ix)+'.pickle', 'wb') as file_:
                cloudpickle.dump(agent_arcs, file_)
  
              file_subgraph_agent_j = 'demand_graph_'+graph+'/subgraph_agent_j_agent_ix='+str(agent_ix)+'.pickle'
  
              with open(file_subgraph_agent_j, 'wb') as f:
                  cloudpickle.dump(subgraph_agent_j, f)
  
              if len(subgraph_agent_j.nodes) <= 2:
                agent_solutions_dict = get_trivial_solution(subgraph_agent_j) 
                end_preproc_time = time.time()
                elapsed_preproc_time = end_preproc_time-start_preproc_time
                agent_arcs_cost = results_analysis_demand_graph.get_assigned_arcs_cost(graph, agent_arcs)
                agent_solutions_dict['elapsed_preproc_time'] = elapsed_preproc_time
                agent_solutions_dict['elapsed_time']= 0
                agent_solutions_dict['agent_arcs_cost']= agent_arcs_cost
              else:
                G = subgraph_agent_j
                end_preproc_time = time.time()
                elapsed_preproc_time = end_preproc_time-start_preproc_time
                classical=True
                start = time.time()
                route, route_cost, subgraph_nodes_cost = run_tsp(subgraph_agent_j, classical)
                #solver_type = 'qpu'
                #sampler = DWaveSolvers.get_solver(solver_type)
        
                # solve and time it
                #route = dwave_networkx.traveling_salesperson(G, sampler=sampler, start=None)
                end = time.time()
                elapsed_time = end-start
                compute_true_min_flag = False
                true_min, true_min_path, agent_arcs_cost, route_cost = results_analysis_demand_graph.get_results_analysis_dwave(graph, subgraph_agent_j, agent_ix, agent_arcs, route, compute_true_min_flag=compute_true_min_flag)
    
                agent_solutions_dict={}    
                agent_solutions_dict['true_min']= true_min
                agent_solutions_dict['true_min_path']= true_min_path
                agent_solutions_dict['route_cost']= route_cost
                agent_solutions_dict['route']= route
                agent_solutions_dict['elapsed_preproc_time'] = elapsed_preproc_time
                agent_solutions_dict['elapsed_time']= elapsed_time
                agent_solutions_dict['agent_arcs_cost']= agent_arcs_cost
              solutions_dict[agent_ix] = agent_solutions_dict
          solutions_dict['elapsed_time'] = time.time() - total_start
        print(solutions_dict)
        # I don't think we need to save this solutions dict anymore, since we have one for each sample
        #network_name=str(graph)
        #directory = 'demand_graph_'+network_name+'/'
        # with open(directory+'solutions_dict_capacity_restriction='+str(capacity_restriction)+'_multi_max_cut='+str(multi_max_cut)+'_worst_case='+str(worst_case)+'_assignment='+str(assignment)+'_redoversized='+str(redoversized)+'.pickle', 'wb') as file_:
        #  cloudpickle.dump(solutions_dict, file_)

    else:
        for j in range(G.m):
          # create subprocess
          # pass in:
          #   indices for assigned arcs (indices wrt the full graph)
          #   arc 
          #   p value, etc. 
          #   run slurm script which launches using command line arguments
          graph_string=' --graph '+graph
          arc_indices = [list(G.edges).index(arc) for arc in assigned_arcs[j]]
          arc_indices = ' '.join([str(ix) for ix in arc_indices])
          arc_indices_string = '--arc_indices '+ arc_indices
          if warm_start:
             warm_start_string = '--warm_start'
          else:
             warm_start_string = '--no-warm_start'
          if vertex_based_flag:
             vertex_based_string = '--vertex_based'
          else:
             vertex_based_string = '--no-vertex_based'
             
          if relaxed:
             relaxed_string = '--relaxed'
          else:
             relaxed_string = '--no-relaxed'
    
          if xy_mixer:
             xy_mixer_string = '--xy_mixer'
          else:
             xy_mixer_string = '--no-xy_mixer'
    
          if dwave:
             dwave_string = '--dwave'
          else:
             dwave_string = '--no-dwave'
    
          penalty_string = ' --penalty ' + str(penalty)
          p_string = ' --p ' + str(p)
          agent_ix_string = ' --agent_ix ' + str(j)
          #process_string=['python3' QAOA_MAEP_0_demand_graph.py '+graph_string+arc_indices_string+warm_start_string+penalty_string+p_string
          
          #subprocess.call(['python3', 'QAOA_MAEP_0_demand_graph.py', graph_string, warm_start_string, penalty_string, p_string])
          arg_names = ['--graph', warm_start_string, '--penalty', '--p', '--agent_ix', '--arc_indices', vertex_based_string, relaxed_string, '--alpha', xy_mixer_string, dwave_string]
          arguments = [graph, '', str(penalty), str(p), str(j), arc_indices, '', '', str(alpha), '', '']
          call_list = ['python3', 'QAOA_MAEP_0_demand_graph.py']
          for arg_name, arg in zip(arg_names, arguments):
            if arg_name=='--arc_indices':
              arg=arg.split(' ')
              call_list = call_list + [arg_name] + arg
            elif any([arg_name==warm_start_string, arg_name==vertex_based_string]):
              call_list = call_list + [arg_name]   
            else:
              call_list = call_list + [arg_name, arg]   
          print('**** running the following command ****')
          command=' '.join(call_list)
          print(' '.join(call_list))
    
          if dwave:
            agent_arcs = assigned_arcs[0]
            initial_path = None
            maxiter=80*p
            subgraph_agent_j = get_subgraph_agent_j(graph, agent_arcs, warm_start, penalty)
            network_name=str(graph)
            directory = 'demand_graph_'+network_name+'/'
            with open(directory+'subgraph_agent_j_agent_ix='+str(agent_ix)+'.pickle', 'wb') as file_:
                cloudpickle.dump(subgraph_agent_j, file_)

            route, elapsed_time = run_qaoa_agent_j(subgraph_agent_j, assigned_arcs, p, initial_path, maxiter=maxiter, betas_gammas_init=None, vertex_based_flag=vertex_based_flag, relaxed=relaxed, alpha=alpha, xy_mixer=xy_mixer, dwave=dwave)
            #result = subprocess.call(command)
            print(route, elapsed_time)
          else:
            ## write to the slurm script
            slurm_file_name = 'maep_0_demand_graph_'+str(graph)+'_p='+str(p)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(j)+'.slurm'
            job_name='demand_graph_'+str(graph)+'_p='+str(p)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(j)+'_vertex_based='+str(vertex_based_flag)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'_xy_mixer='+str(xy_mixer)
      
            # remove file if exists
            try:
              os.remove(slurm_file_name)
            except:
              pass
            with open(slurm_file_name, 'a') as file_:
              file_.write('#!/bin/bash\n')
              file_.write('#SBATCH --ntasks=1\n')
              file_.write('#SBATCH --mem-per-cpu=80G\n')
              file_.write('#SBATCH --cpus-per-task=1\n')
              file_.write('#SBATCH --time=1:00:00\n')
              file_.write('#SBATCH --partition=epyc-64\n')
              file_.write('#SBATCH --job-name='+job_name+'\n')
              file_.write('module purge\n')
              file_.write('eval "$(conda shell.bash hook)"\n')
              file_.write('conda activate first_mamba_session\n')
              file_.write(command)
      
            # run the slurm jobs
            slurm_call_list = ['sbatch', slurm_file_name]
            command=' '.join(slurm_call_list)
            print('slurm will run the following:')
            print(command)
            result = subprocess.call(slurm_call_list)

