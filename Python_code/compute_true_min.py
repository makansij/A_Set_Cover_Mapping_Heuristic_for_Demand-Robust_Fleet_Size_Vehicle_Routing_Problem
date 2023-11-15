#!/usr/bin/env python
# coding: utf-8

from qiskit_optimization.algorithms import MinimumEigenOptimizer

import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle
import main_maep_demand_graph


from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from QAOA_MAEP_0_demand_graph import *
from results_analysis_demand_graph import *

from main_maep_demand_graph import *
import main_maep_demand_graph
import numpy as np
import matplotlib.pyplot as plt


## compute true min first 
#assigned_arcs=[(0,1), (1,2), (3,4),(4,5), (6,7), (7,8), (9,10),(10,11)]
#agent_arcs=assigned_arcs
#graph='16_8_1_pairs'
#warm_start = False
#penalty = 10
#agent_ix = 0
#relaxed = False
#
#subgraph_agent_j = get_subgraph_agent_j(graph, agent_arcs, warm_start, penalty)
#true_min, true_min_path, assigned_arcs_cost = compute_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)

# compute true min first 
assigned_arcs=[(0,1), (2,3), (4,5), (6,7), (8,9), (10,11), (12,13), (14, 15)]
agent_arcs=assigned_arcs
graph='16_8_1_non_homo'
warm_start = False
penalty = 10
agent_ix = 0
relaxed = False

subgraph_agent_j = get_subgraph_agent_j(graph, agent_arcs, warm_start, penalty)
true_min, true_min_path, assigned_arcs_cost = compute_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)


# compute true min first 
assigned_arcs=[(0,1), (2,3), (4,5), (6,7)]
agent_arcs=assigned_arcs
graph='8_4_1_non_homo'
warm_start = False
penalty = 10
agent_ix = 0
relaxed = False

subgraph_agent_j = get_subgraph_agent_j(graph, agent_arcs, warm_start, penalty)
true_min, true_min_path, assigned_arcs_cost = compute_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)


#graph='32_16_1_non_homo'
#warm_start = False
#penalty_vals = [1, 5,10,100]
#agent_ix = 0
#relaxed = False
#p_vals = [1, 2, 3, 5, 10]
#penalty=10
#assigned_arcs=[(0,1), (2,3), (4,5), (6,7), (8,9),(10,11),(12,13),(14,15), (16,17), (18,19), (20,21), (22, 23), (24,25), (26, 27), (28, 29), (30, 31)]
#
#subgraph_agent_j = get_subgraph_agent_j(graph, assigned_arcs, False, penalty)
#curr_min, curr_min_path, assigned_arcs_cost = compute_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)
#
#
