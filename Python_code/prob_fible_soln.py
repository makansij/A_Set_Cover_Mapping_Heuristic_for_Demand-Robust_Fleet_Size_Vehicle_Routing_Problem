#!/usr/bin/env python
# coding: utf-8

# In[9]:


from qiskit_optimization.algorithms import MinimumEigenOptimizer


# In[10]:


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


# In[11]:


from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from QAOA_MAEP_0_demand_graph import *
from results_analysis_demand_graph import *


# ### Vertex-based

# In[12]:


from main_maep_demand_graph import *


# # Plots

# ## Plots - various alphas, probability of feasible solution

# ### penalty=10

# In[18]:


import main_maep_demand_graph
import numpy as np
import matplotlib.pyplot as plt

    
# In[24]:


def get_prob_feasible_soln(subgraph_agent_j, G, counts):
    total = 0
    total_feasible = 0
    for item in counts.items():
        if is_feasible(subgraph_agent_j, item[0]):
            total_feasible += item[1]
        total += item[1]
    prob_feasible = np.float64(total_feasible)/np.float64(total)
    return prob_feasible


# In[25]:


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
    

graph='8_4_1_non_homo'
warm_start = False
agent_ix = 0
relaxed = False
alphas = [0.01, 0.1, 0.3, 0.5, 1.0]
p_vals = [1, 2, 3, 5, 10]
penalty_vals = [1, 5, 10, 100]
for penalty in penalty_vals:
  for p in p_vals:
    for alpha in alphas:
        # load res sample
        # get counts from 10,000 shots
        counts, fible_solns, weighted_obj_fn_value, true_min, true_min_path, assigned_arcs_cost = get_results_analysis(p, graph, warm_start, penalty, agent_ix, relaxed, alpha)
        assigned_arcs = [(0,1),(2,3),(4,5),(6,7)]
        subgraph_agent_j = QAOA_MAEP_0_demand_graph.get_subgraph_agent_j(graph, assigned_arcs, warm_start, penalty)
        
        prob_fible = get_prob_feasible_soln(subgraph_agent_j, graph, counts)
        file_name_prob_feasible = 'demand_graph_'+graph+'/prob_fible_soln_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'.pickle'
        
        with open(file_name_prob_feasible, 'wb') as f:
            cloudpickle.dump(prob_fible, f)


#graph='16_8_1_pairs'
#warm_start = False
#agent_ix = 0
#relaxed = False
#alphas = [0.01, 0.1, 0.3, 0.5, 1.0]
#p_vals = [1, 2, 3, 5, 10]
#penalty_vals = [1, 5, 10, 100]
#for penalty in penalty_vals:
#  for p in p_vals:
#    for alpha in alphas:
#        # load res sample
#        # get counts from 10,000 shots
#        counts, fible_solns, weighted_obj_fn_value, true_min, true_min_path, assigned_arcs_cost = get_results_analysis(p, graph, warm_start, penalty, agent_ix, relaxed, alpha)
#        assigned_arcs = [(0,1), (1,2), (3,4),(4,5), (6,7), (7,8), (9,10), (10,11)]
#        subgraph_agent_j = QAOA_MAEP_0_demand_graph.get_subgraph_agent_j(graph, assigned_arcs, warm_start, penalty)
#        
#        prob_fible = get_prob_feasible_soln(subgraph_agent_j, graph, counts)
#        file_name_prob_feasible = 'demand_graph_'+graph+'/prob_fible_soln_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'.pickle'
#        
#        with open(file_name_prob_feasible, 'wb') as f:
#            cloudpickle.dump(prob_fible, f)
#
