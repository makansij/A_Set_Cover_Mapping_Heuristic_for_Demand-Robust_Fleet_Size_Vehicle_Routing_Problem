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


from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from QAOA_MAEP_0_vehicle_routing_wo_time import *
from main_maep_vehicle_routing import *

# ### Set up graph
G_3_4 = nx.DiGraph()
G_3_4.add_nodes_from([0,1,2])
G_3_4.add_edges_from([(0,1),(1,2),(0,2),(2,0)])
G_3_4.origin_destination_tuples=[(0,2)]

# ### Set up graph
G_4_6 = nx.DiGraph()                                                 
G_4_6.add_nodes_from([0,1,2,3])                                    
G_4_6.add_edges_from([(0,1),(1,2),(2,3),(3,0),(0,2),(2,0)])        
G_4_6.origin_destination_tuples=[(0,0)]

## utility functions

def get_counts(G, res_sample, p):
    optimal_theta = res_sample['x']
    backend = Aer.get_backend('qasm_simulator')
    qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:])
    counts = invert_counts(execute(qc, backend).result().get_counts())
    return  counts

def get_prob_feasible_soln(qc, G, counts):
    total = 0
    total_feasible = 0
    for item in counts.items():
        if is_feasible_boolean_obj_vehicle_routing_wo_time(qc, G, item[0]):
            total_feasible += item[1]
        total += item[1]
    prob_feasible = np.float64(total_feasible)/np.float64(total)
    return prob_feasible

def get_feasible_solns(qc, G, counts):
    fible_solns=[]
    for item in counts.items():
        if is_feasible_boolean_obj_vehicle_routing_wo_time(qc, G, item[0]):
            fible_solns.append((item[0],item[1]))
    return fible_solns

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



parser = argparse.ArgumentParser(description='analyze results for maep vehicle routing')
parser.add_argument('--graph', type=str, default='', help='which graph? ')
parser.add_argument('--warm_start', action=argparse.BooleanOptionalAction)
parser.add_argument('--penalty', type=int, default=1, help='penalty ')
parser.add_argument('--p', type=int, default=1, help=' circuit depth ')


network_name = str(len(G.nodes))+'_'+str(len(G.edges))
directory = 'vehicle_routing_'+network_name+'/'
maxiter=60*p

# Add attributes to G
G.warm_start = warm_start
G.penalty = penalty
G.p = p

network_name=str(len(G.nodes))+'_'+str(len(G.edges))+'_'+str(len(G.origin_destination_tuples))
directory = 'vehicle_routing_'+network_name+'/'

# read in the res_sample file
print('analyzing results for network '+str(network_name))
# produce circuit again
# get 
with open(directory+'maep_0_vehicle_routing_res_sample_p='+str(p)+'_maxiter='+str(maxiter)+'_'+network_name+'_warm_start='+str(G.warm_start)+'_penalty='+str(G.penalty)+'.pickle', 'rb') as file_:
    res_sample = cloudpickle.load(file_)

qc = qc_circuit_vehicle_routing(G)
counts = get_counts(G, res_sample, p)
prob_feasible = get_prob_feasible_soln(qc, counts)
fible_solns = get_feasible_solns(counts)
weighted_avg = get_weighted_avg_obj_fn_value_of_feasible_solns(fible_solns)
results_names=['prob_feasible','weighted_avg']
results=[prob_feasible, weighted_avg]
results_w_names_zipped=zip(results_names, results)
for results_w_names in results_w_names_zipped:
  name = results_w_names[0]
  results = results_w_names[1]
  with open(directory+'maep_0_vehicle_routing_res_sample_p='+str(p)+'_i='+str(i)+'_maxiter='+str(maxiter)+'_H3vii_'+network_name+'_'+str(name)+'.pickle', 'wb') as file_:
      cloudpickle.dump(results, file_)
  
# get  probability using the parameters found previously
optimal_solution_dicts = get_optimal_solution_dicts_3_4()
success_prob = get_success_prob(G, res_sample, optimal_solution_dicts, p)
# save success probability
with open(directory+"feasible_prob_p="+str(p)+"_i="+str(i)+".pickle", "wb") as file_:
    cloudpickle.dump(success_prob, file_)
Success_prob_p += [success_prob]


