#!/usr/bin/env python
# coding: utf-8

# In[1]:



import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages')


# In[3]:


# from qiskit_optimization.algorithms import MinimumEigenOptimizer


# In[ ]:


import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle

# import results_analysis_demand_graph

from QAOA_MAEP_0_demand_graph import *
from results_analysis_demand_graph import *
import main_maep_demand_graph


# In[ ]:
graphs=['30_60_5', '100_2000_20', '200_2000_50']
a_bs=['1_5']
a_v_b_vs=['10_50','40_50','10_500']
for graph in graphs:
  for a_b in a_bs:
    for a_v_b_v in a_v_b_vs:
      for trial in range(10):
        name = graph+'_'+a_b+'_'+a_v_b_v+'_'+str(trial)
        V,E,m,a,b,a_v,b_v,trial = [int(x) for x in name.split('_')]
        new_graph = get_new_graph(V,E,m,a,b,a_v,b_v)
        with open('G_'+name+'.pickle', 'wb') as file_:
            cloudpickle.dump(new_graph, file_)

