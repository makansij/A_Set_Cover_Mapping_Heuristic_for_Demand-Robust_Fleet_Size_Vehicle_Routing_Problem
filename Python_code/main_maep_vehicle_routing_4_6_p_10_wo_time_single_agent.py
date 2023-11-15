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

# ### Set up graph
G = nx.DiGraph()                                                 
G.add_nodes_from([0,1,2,3])                                    
G.add_edges_from([(0,1),(1,2),(2,3),(3,0),(0,2),(2,0)])        
nx.draw(G, with_labels=True, alpha=0.8, node_size=500)
G.origin_destination_tuples=[(0,3)]
G.penalty=1
G.warm_start=True
network_name=str(len(G.nodes))+'_'+str(len(G.edges))
qc=qc_circuit_vehicle_routing(G)


if G.penalty!=1:
  directory = 'vehicle_routing_'+network_name+'_wo_time_single_agent_penalty'+'/'
else:
  directory = 'vehicle_routing_'+network_name+'_wo_time_single_agent'+'/'

#N = 5
#p_values = [10, 5, 1]
N = 5
p_values = [10]
A_p_values = []
A_p_success_values = []
for p in p_values:
    Success_prob_p = []
    Expected_values_p = []
    for i in range(N):
        print('run QAOA potentially with different random seed')
        res_sample = run_qaoa(G, p)
        maxiter=60*p
        # pickle the res_sample
        with open(directory+'maep_0_vehicle_routing_res_sample_p='+str(p)+'_i='+str(i)+'_maxiter='+str(maxiter)+'_H3vii_'+network_name+'_wo_time_single_agent'+'.pickle', 'wb') as file_:
            cloudpickle.dump(res_sample, file_)
        print('get the histogram of the counts')
        counts = get_counts(G, res_sample, p)
        x,y = get_histogram(qc, G, counts, p, boolean_obj_vehicle_routing)
        with open(directory+'x_y_p='+str(p)+'_i='+str(i)+'_H3vii_'+network_name+'_wo_time_single_agent'+'.pickle', 'wb') as file_:
            cloudpickle.dump(zip(x,y), file_)

        print('compute expected value of the histogram')
        E_p = compute_energy(qc, G, counts)
        Expected_values_p.append(E_p)
       
    # get Expected value data point
    print('compute average of the expected values for p='+str(p))
    A_p = np.mean(Expected_values_p)
    print('A_p=average for p='+str(p))
    print('plot the data point: (A_p, p)')
    A_p_values.append(A_p)
    
    with open(directory+'A_p='+str(p)+'_H3vii_'+network_name+'_wo_time_single_agent'+'.pickle', 'wb') as file_:
        cloudpickle.dump((A_p_values), file_)

        #optimal_solution_dict = get_optimal_solution_dict()
        #success_prob = get_success_prob(G, res_sample, optimal_solution_dict, p)
        ## save success probability
        #with open(directory+"success_prob_p="+str(p)+"_i="+str(i)+".pickle", "wb") as file_:
        #    cloudpickle.dump(success_prob, file_)
        #Success_prob_p += [success_prob]




