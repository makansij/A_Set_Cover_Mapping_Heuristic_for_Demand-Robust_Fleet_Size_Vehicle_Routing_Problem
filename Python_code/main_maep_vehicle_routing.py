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
from QAOA_MAEP_0_vehicle_routing import *

# ### Set up graph
# - Graph has 4 vertices, 6 arcs
# - see picture in "vertex-based-encoding"

# In[53]:


G = nx.DiGraph()
G.add_nodes_from([0,1,2])
G.add_edges_from([(0,1),(1,2),(0,2),(2,0)])
nx.draw(G, with_labels=True, alpha=0.8, node_size=500)
G.origin_destination_tuples=[(0,2)]

qc=qc_circuit_vehicle_routing(G)

# p is the number of QAOA alternating operators
p = 5
obj = get_black_box_objective(qc, G, p)
init_point = np.array([0.81069872, 2.2067517, 0.81069872, 2.2067517, 0.81069872, 2.2067517, 0.81069872, 2.2067517, 0.81069872, 2.2067517])

#p = 1
#obj = get_black_box_objective(qc, G, p)
#init_point = np.array([0.81069872, 2.2067517])

maxiter=500
res_sample = minimize(obj, init_point, method='Nelder-Mead', options={'maxiter':maxiter, 'disp': True})

# pickle the result
with open('maep_0_vehicle_routing_res_sample_p='+str(p)+'_maxiter='+str(maxiter)+'_H2.pickle', 'wb') as file_:
    cloudpickle.dump(res_sample, file_)


optimal_theta = res_sample['x']
qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:])
backend = Aer.get_backend('qasm_simulator')
counts = invert_counts(execute(qc, backend).result().get_counts())
with open('maep_0_vehicle_routing_counts_p='+str(p)+'_maxiter='+str(maxiter)+'_H2.pickle', 'wb') as file_:
    cloudpickle.dump(counts, file_)


