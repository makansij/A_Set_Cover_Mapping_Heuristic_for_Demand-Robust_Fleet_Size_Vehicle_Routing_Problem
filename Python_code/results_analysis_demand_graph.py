#!/usr/bin/env python
# coding: utf-8

# In[1]:

import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages') 


# In[51]:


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

from qiskit.algorithms.minimum_eigen_solvers.qaoa import QAOAAnsatz
from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from QAOA_MAEP_0_demand_graph import *
import QAOA_MAEP_0_demand_graph 
import qaoa_vertex_based

## utility functions

def get_path_from_x(x, subgraph_agent_j):
    edge_list = []
    edges = list(subgraph_agent_j.edges)
    for ix, bit in enumerate(x):
        if bit=='1':
            edge_list.append(edges[ix])
    return edge_list

def get_x_from_path(path, subgraph_agent_j):
    x =''
    for ix, arc in enumerate(list(subgraph_agent_j.edges)):
        if arc in path:
            x=x+'1'
        else:
            x=x+'0'
    return x    

def get_top_k(counts, k):
    sorted_counts = sorted(counts.items(), key=lambda x:x[1])
    return sorted_counts[-k:]

def get_last_k(counts, k):
    sorted_counts = sorted(counts.items(), key=lambda x:x[1])
    return sorted_counts[:k]
    
def get_counts(G, assigned_arcs, res_sample, p, initial_path):
    optimal_theta = res_sample['x']
    backend = Aer.get_backend('qasm_simulator')
    qc = get_qaoa_circuit(G, assigned_arcs, optimal_theta[:p], optimal_theta[p:], initial_path)
    counts = invert_counts(execute(qc, backend).result().get_counts())
    return  counts

def get_counts_vertex_based(C, p, result):
    ansatz = QAOAAnsatz(C, p).decompose()
    angles = result
    qc = ansatz.bind_parameters(angles)
    qc.measure_all()
    backend = Aer.get_backend('qasm_simulator')
    counts = QAOA_MAEP_0_demand_graph.invert_counts(execute(qc, backend).result().get_counts())
    return counts 


def get_prob_feasible_soln(qc, G, counts):
    total = 0
    total_feasible = 0
    for item in counts.items():
        if is_feasible_demand_graph(qc, G, item[0]):
            total_feasible += item[1]
        total += item[1]
    prob_feasible = np.float64(total_feasible)/np.float64(total)
    return prob_feasible

def get_feasible_solns(subgraph_agent_j, counts):
    fible_solns=[]
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    # create qp without objective
    qp = qaoa_vertex_based.get_qp_wo_objective(subgraph_agent_j)
    offset = 2*num_positions
    for item in counts.items():
        x=[int(x) for x in item[0]]
        qp_val = qp.objective.evaluate(x)
        test_val = qp_val+offset
        if test_val == 0:
            fible_solns.append(item)
    return fible_solns

def is_feasible(subgraph_agent_j, bitstring):
    fible_solns=[]
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    # create qp without objective
    qp = qaoa_vertex_based.get_qp_wo_objective(subgraph_agent_j)
    offset = 2*num_positions
    x=[int(x) for x in bitstring]
    qp_val = qp.objective.evaluate(x)
    test_val = qp_val + offset
    if test_val == 0:
        return True
    return False





def get_weighted_avg_obj_fn_value_of_feasible_solns(qc, G, fible_solns):
    # weighted by the counts
    num = 0
    den = 0
    for bitstring_counts in fible_solns:
        # be sure to use H1_obj
        obj_val = H1_obj(qc, G, bitstring_counts[0])
        den += bitstring_counts[1]
        num += obj_val*bitstring_counts[1]
    weighted_avg = np.float64(num)/np.float64(den)
    return weighted_avg


if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 results_analysis.py  --graph 3_4_1 --warm_start --penalty 10 --p 1'
    parser = argparse.ArgumentParser(description='run maep vehicle routing.')
    parser.add_argument('--graph', type=str, default='', help='which graph? ')
    parser.add_argument('--warm_start', action=argparse.BooleanOptionalAction)
    parser.add_argument('--penalty', type=int, default=1, help='penalty ')
    parser.add_argument('--p', type=int, default=1, help=' circuit depth ')
    
    args = parser.parse_args()
    warm_start = args.warm_start
    penalty = args.penalty
    graph = args.graph
    p = args.p
    
    if graph=='3_4_1':
      G = G_3_4_1
    if graph=='4_6_1':
      G = G_4_6_1
    if graph=='4_6_2':
      G = G_4_6_2
    
    
    maxiter=60*p
    
    # Add attributes to G
    G.warm_start = warm_start
    G.penalty = penalty
    G.p = p
    
    network_name=str(len(G.nodes))+'_'+str(len(G.edges))+'_'+str(len(G.origin_destination_tuples))
    directory = 'vehicle_routing_'+network_name+'/'
 
    # read in the res_sample file
    file_name = directory+'maep_0_vehicle_routing_res_sample_p='+str(p)+'_maxiter='+str(maxiter)+'_'+network_name+'_warm_start='+str(G.warm_start)+'_penalty='+str(G.penalty)+'.pickle'
    print(file_name)
    #with open(file_name, 'rb') as file_:
    #    res_sample = cloudpickle.load(file_)
   
    ## run circuit  
    #qc = qc_circuit_vehicle_routing(G)
    #counts = get_counts(G, res_sample, p)

    ## Metrics
    #prob_feasible = get_prob_feasible_soln(qc, G, counts)
    #fible_solns = get_feasible_solns(qc, G, counts)
    #weighted_avg = get_weighted_avg_obj_fn_value_of_feasible_solns(qc, G, fible_solns)
    ## TODO: Approximation Ratio, Energy


    #results_names=['prob_feasible', 'weighted_avg']
    #results=[prob_feasible, weighted_avg]
    #results_w_names_zipped=zip(results_names, results)
    #for results_w_names in results_w_names_zipped:
    #  name = results_w_names[0]
    #  results = results_w_names[1]
    #  with open(directory+str(name)+'_p='+str(p)+'_maxiter='+str(maxiter)+'_'+network_name+'_warm_start='+str(G.warm_start)+'_penalty='+str(G.penalty)+'.pickle', 'wb') as file_:
    #      cloudpickle.dump(results, file_)
      
