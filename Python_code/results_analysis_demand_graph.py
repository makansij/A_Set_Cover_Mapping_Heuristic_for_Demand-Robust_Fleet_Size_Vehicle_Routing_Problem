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

from qiskit.algorithms.minimum_eigen_solvers.qaoa import QAOAAnsatz
from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from QAOA_MAEP_0_demand_graph import *
import QAOA_MAEP_0_demand_graph 
import qaoa_vertex_based
import main_maep_demand_graph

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

def get_counts_vertex_based(subgraph_agent_j, C, p, result, xy_mixer):
    if xy_mixer:
      qc_initial_state = qaoa_vertex_based.qc_get_initial_state(subgraph_agent_j)
      qc_mixer = qaoa_vertex_based.qc_get_mixer(subgraph_agent_j)
      ansatz = QAOAAnsatz(C, p,  initial_state=qc_initial_state, mixer_operator=qc_mixer).decompose()
    else:
      ansatz = QAOAAnsatz(C, p).decompose()
    angles = result
    qc = ansatz.bind_parameters(angles)
    qc.measure_all()
    backend = Aer.get_backend('aer_simulator') # options={'max_memory_mb':100000})
    raw_counts = execute(qc, backend, shots=100000).result().get_counts()
    counts = QAOA_MAEP_0_demand_graph.invert_counts(raw_counts)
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
    for item in counts.items():
        x=[int(x) for x in item[0]]
        qp_val = qp.objective.evaluate(x)
        if qp_val == 0:
            fible_solns.append(item)
    return fible_solns

def is_feasible(subgraph_agent_j, bitstring):
    fible_solns=[]
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    # create qp without objective
    qp = qaoa_vertex_based.get_qp_wo_objective(subgraph_agent_j)
    x=[int(x) for x in bitstring]
    qp_val = qp.objective.evaluate(x)
    if qp_val == 0:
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


def get_path_cost(subgraph_agent_j, path):
    obj_val = 0
    for arc in path:
        obj_val = obj_val + subgraph_agent_j.edges[arc]['weight']
    return obj_val

def get_path_from_perm(perm):
    return [(perm[ix], perm[ix+1]) for ix in range(len(perm)-1)] 

def get_assigned_arcs_cost(graph, assigned_arcs):
    assigned_arcs_cost = 0 
    G = eval('main_maep_demand_graph.G_'+str(graph))
    edge_list = G.edge_list
    weights_dict = G.weights_dict
    for edge in assigned_arcs:
      assigned_arcs_cost += G.weights_dict[edge]
    return assigned_arcs_cost

def get_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix):

    file_true_min_cost = 'demand_graph_'+graph+'/true_min_cost_'+str(graph)+'_agent_ix='+str(agent_ix)+'.pickle'

    with open(file_true_min_cost, 'rb') as f:
        true_min_cost = cloudpickle.load(f)

    file_true_min_path = 'demand_graph_'+graph+'/true_min_path_'+str(graph)+'_agent_ix='+str(agent_ix)+'.pickle'

    with open(file_true_min_path, 'rb') as f:
        true_min_path = cloudpickle.load(f)

    file_assigned_arcs_cost = 'demand_graph_'+graph+'/assigned_arcs_cost_'+str(graph)+'_agent_ix='+str(agent_ix)+'.pickle'

    with open(file_assigned_arcs_cost, 'rb') as f:
        assigned_arcs_cost = cloudpickle.load(f)

    return true_min_cost, true_min_path, assigned_arcs_cost

def compute_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix):
    curr_min = np.inf
    curr_min_path = None
    assigned_arcs_cost = get_assigned_arcs_cost(graph, assigned_arcs)
    for perm in itertools.permutations(subgraph_agent_j.nodes):
        path = get_path_from_perm(perm)
        obj_val_path = get_path_cost(subgraph_agent_j, path)
        if obj_val_path < curr_min:
            curr_min = obj_val_path
            curr_min_path = path

    file_true_min_cost = 'demand_graph_'+graph+'/true_min_cost_'+str(graph)+'_agent_ix='+str(agent_ix)+'.pickle'

    with open(file_true_min_cost, 'wb') as f:
        cloudpickle.dump(curr_min, f)

    file_true_min_path = 'demand_graph_'+graph+'/true_min_path_'+str(graph)+'_agent_ix='+str(agent_ix)+'.pickle'

    with open(file_true_min_path, 'wb') as f:
        cloudpickle.dump(curr_min_path, f)

    file_assigned_arcs_cost = 'demand_graph_'+graph+'/assigned_arcs_cost_'+str(graph)+'_agent_ix='+str(agent_ix)+'.pickle'

    with open(file_assigned_arcs_cost, 'wb') as f:
        cloudpickle.dump(assigned_arcs_cost, f)

    return curr_min, curr_min_path, assigned_arcs_cost


def get_results_analysis(p, graph, warm_start, penalty, agent_ix, relaxed, alpha, xy_mixer, dwave):


    file_name_assigned_arcs = 'demand_graph_'+graph+'/maep_0_demand_graph_assigned_arcs_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'.pickle'
 
    with open(file_name_assigned_arcs, 'rb') as f:
        assigned_arcs = cloudpickle.load(f)
 
    file_name_initial_path = 'demand_graph_'+graph+'/maep_0_demand_graph_initial_path_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'.pickle'
    with open(file_name_initial_path, 'rb') as f:
        initial_path = cloudpickle.load(f)
 
    file_name_res_sample = 'demand_graph_'+graph+'/maep_0_demand_graph_res_sample_p='+str(p)+'_'+str(graph)+'_agent_ix='+str(agent_ix)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_vertex_based=True_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'_xy_mixer='+str(xy_mixer)+'.pickle'
    with open(file_name_res_sample, 'rb') as f:
        res_sample = cloudpickle.load(f)
 
    results = res_sample
    subgraph_agent_j = QAOA_MAEP_0_demand_graph.get_subgraph_agent_j(graph, assigned_arcs, warm_start, penalty)
    true_min, true_min_path, assigned_arcs_cost = get_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)
    qp = qaoa_vertex_based.get_qp(subgraph_agent_j)
    C, offset = QAOA_MAEP_0_demand_graph.get_cost_operator(subgraph_agent_j)
    counts = get_counts_vertex_based(subgraph_agent_j, C, p, results, xy_mixer)
     
    fible_solns = get_feasible_solns(subgraph_agent_j, counts)
    total_counts = sum(list(counts.values()))
    
    # Average objective value of the feasible solutions
    weighted_obj_fn_value = get_fible_weighted_obj(qp, fible_solns)
 
    return counts, fible_solns, weighted_obj_fn_value, true_min, true_min_path, assigned_arcs_cost

def get_fible_weighted_obj(qp, fible_solns):
    weighted_sum = 0
    for bitstring_count in fible_solns:
        bitstring = bitstring_count[0]
        count = bitstring_count[1]
        fible_bit_list = [int(x) for x in bitstring]
        obj_val = qp.objective.evaluate(fible_bit_list)
        weighted_sum = weighted_sum + obj_val*count
    return weighted_sum

def get_results_analysis_dwave(graph, subgraph_agent_j, agent_ix, assigned_arcs, route, compute_true_min_flag=False):

    if compute_true_min_flag:
        true_min, curr_min_path, agent_arcs_cost = compute_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)

    try:
      # get true min, compare with min from dwave
      true_min, true_min_path, agent_arcs_cost = get_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)
    except:
      print('either there was an error, or true min not available yet')
      true_min='None'
      true_min_path='None' 
      agent_arcs_cost = get_assigned_arcs_cost(graph, assigned_arcs)
      print('but agent_arcs_cost is ', agent_arcs_cost)
    
    path = get_path_from_perm(route)
    route_cost = get_path_cost(subgraph_agent_j, path) 
    return true_min, true_min_path, agent_arcs_cost, route_cost


def get_graph(G_str):
    with open('G_'+G_str+'.pickle', 'rb') as file_:
      graph=cloudpickle.load(file_)
    return graph

def get_solutions_dict(G_str, capacity_restriction, multi_max_cut, worst_case, assignment, redoversized, capacitated, sample=None):
    graph=get_graph(G_str)
    directory = 'demand_graph_'+G_str+'/'
    if sample==None:
      with open(directory+'solutions_dict_capacity_restriction='+str(capacity_restriction)+'_multi_max_cut='+str(multi_max_cut)+'_worst_case='+str(worst_case)+'_assignment='+str(assignment)+'_redoversized='+str(redoversized)+'_capacitated='+str(capacitated)+'.pickle', 'rb') as file_:
        solutions_dict = cloudpickle.load(file_)
    else:
      with open(directory+'solutions_dict_capacity_restriction='+str(capacity_restriction)+'_multi_max_cut='+str(multi_max_cut)+'_worst_case='+str(worst_case)+'_assignment='+str(assignment)+'_redoversized='+str(redoversized)+'_capacitated='+str(capacitated)+'_sample='+str(sample)+'.pickle', 'rb') as file_:
        solutions_dict = cloudpickle.load(file_)
    return solutions_dict

def get_subgraph(G_str, agent_ix):
    exec('graph=main_maep_demand_graph.G_'+G_str)
    directory = 'demand_graph_'+G_str+'/'
    
    with open(directory+'subgraph_agent_j_agent_ix='+str(agent_ix)+'.pickle', 'rb') as file_:
        subgraph_agent_j=cloudpickle.load(file_)
    return subgraph_agent_j

def get_assigned_arcs(G_str, agent_ix):
    graph=get_graph(G_str)
    directory = 'demand_graph_'+G_str+'/'
    
    with open(directory+'assigned_arcs_agent_ix='+str(agent_ix)+'.pickle', 'rb') as file_:
        assigned_arcs=cloudpickle.load(file_)
    return assigned_arcs
    
def get_objective_value(solutions_dict):
    try:
      return  max([item[1]['total_cost'] for item in solutions_dict.items() if item[0] not in ('elapsed_time', 'elapsed_preproc_time')])
    except:
      return  max([item[1]['route_cost'] + item[1]['agent_arcs_cost'] for item in solutions_dict.items() if item[0] not in ('elapsed_time', 'elapsed_preproc_time')])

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
    file_name = directory+'maep_0_vehicle_routing_res_sample_p='+str(p)+'_maxiter='+str(maxiter)+'_'+network_name+'_warm_start='+str(G.warm_start)+'_penalty='+str(G.penalty)+'_alpha='+str(alpha)+'.pickle'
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
      
