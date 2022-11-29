#!/usr/bin/env python
# coding: utf-8

# In[1]:


from IPython.core.display import display, HTML
display(HTML("<style>.container { width:100% !important; }</style>"))

import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages')


import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle

from qaoa_maep_0 import run_qaoa

G = nx.Graph()
G.add_nodes_from([0, 1, 2])
G.add_edges_from([(0, 1), (1, 2), (0,2), (2, 1)])
nx.draw(G, with_labels=True, alpha=0.8, node_size=500)

# ### Graphs/plots (for n=3)

# In[46]:


N = 1
p_values = [1, 5, 10, 50]
for p in p_values:
    Expected_values_p = []
    Variance_values_p = []
    for i in range(N):
        print('run QAOA potentially with different random seed')
        res_sample = run_qaoa(G, p)
        print('get the histogram of the counts')
        counts = get_counts(res_sample, p)
        x,y = get_histogram(G, counts)
        print('compute expected value of the histogram')
        Expected_values_p.append(E_p)
        print('compute variance of the histogram')
        Variance_values_p.append(V_p)
        
    # get Expected value data point
    print('compute average of the expected values for p='+str(p))
    print('A_p=average for p='+str(p))
    print('plot the data point: (A_p, p)')

    # get Variance data point
    print('compute average of the variances values for p='+str(p))
    print('V_p= average of variances for p='+str(p))
    print('plot the data point: (V_p, p)')
        


