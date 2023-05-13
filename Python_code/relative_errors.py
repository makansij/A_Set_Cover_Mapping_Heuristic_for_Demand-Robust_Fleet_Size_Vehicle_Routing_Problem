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


# compute true min first 
assigned_arcs=[(0,1),(2,3),(4,5),(6,7)]
agent_arcs=assigned_arcs
graph='8_4_1_non_homo'
warm_start = False
penalty = 100
agent_ix = 0
alpha = 0.01
relaxed = False

subgraph_agent_j = get_subgraph_agent_j(graph, agent_arcs, warm_start, penalty)
true_min, true_min_path, assigned_arcs_cost = compute_true_min(graph, assigned_arcs, subgraph_agent_j, agent_ix)


p_vals = [1, 2, 3, 5, 10]
Rel_errors = []
for p in p_vals:
    counts, fible_solns, avg_fible_obj_val, true_min, true_min_path, assigned_arcs_cost = get_results_analysis(p, graph, warm_start, penalty, agent_ix, relaxed, alpha)
    num_fible_solns = sum([item[1] for item in fible_solns])
    offset= num_fible_solns*assigned_arcs_cost
    true_obj_val = float(true_min + assigned_arcs_cost)
    numerator = (float(avg_fible_obj_val + offset) - true_obj_val)/float(num_fible_solns)
    Rel_err = numerator/float(true_obj_val)
    Rel_errors.append(Rel_err)        

Rel_errors_pruned = []
p_vals_rel_errs=list(zip(p_vals, Rel_errors))
for item in p_vals_rel_errs:
    if item[1]<0:
        continue
    else:
        Rel_errors_pruned.append(item)

x=[item[0] for item in Rel_errors_pruned]
y=[item[1] for item in Rel_errors_pruned]

file_name_Rel_errors_pruned = 'demand_graph_'+graph+'/Rel_errors_pruned_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'.pickle'

with open(file_name_Rel_errors_pruned, 'wb') as f:
    cloudpickle.dump(Rel_errors_pruned, f)

#
## ### penalty=100
#
## In[10]:
#
#
#import main_maep_demand_graph
#import numpy as np
#import matplotlib.pyplot as plt
#
#graph='8_4_1_non_homo'
#warm_start = False
#penalty = 100
#agent_ix = 0
#relaxed = False
#p_vals = [1, 2, 3, 5, 10]
#Rel_errors = []
#for p in p_vals:
#    counts, fible_solns, avg_fible_obj_val, true_min, true_min_path, assigned_arcs_cost = get_results_analysis(p, graph, warm_start, penalty, agent_ix, relaxed, alpha)
#    num_fible_solns = sum([item[1] for item in fible_solns])
#    offset= num_fible_solns*assigned_arcs_cost
#    true_obj_val = float(true_min + assigned_arcs_cost)
#    numerator = (float(avg_fible_obj_val + offset) - true_obj_val)/float(num_fible_solns)
#    Rel_err = numerator/float(true_obj_val)
#    Rel_errors.append(Rel_err)        
#
#Rel_errors_pruned = []
#p_vals_rel_errs=list(zip(p_vals, Rel_errors))
#for item in p_vals_rel_errs:
#    if item[1]<0:
#        continue
#    else:
#        Rel_errors_pruned.append(item)
#
#x=[item[0] for item in Rel_errors_pruned]
#y=[item[1] for item in Rel_errors_pruned]
#
#file_name_Rel_errors_pruned = 'demand_graph_'+graph+'/Rel_errors_pruned_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'.pickle'
#
#with open(file_name_Rel_errors_pruned, 'wb') as f:
#    cloudpickle.dump(Rel_errors_pruned, f)
#
#
## ## Plots with relax pre-solve
#
## #### penalty = 10
#
## In[11]:
#
#
#import main_maep_demand_graph
#import numpy as np
#import matplotlib.pyplot as plt
#
#graph='8_4_1_non_homo'
#warm_start = False
#penalty = 10
#agent_ix = 0
#relaxed = True
#p_vals = [1, 2, 3, 5, 10]
#Rel_errors = []
#for p in p_vals:
#    counts, fible_solns, avg_fible_obj_val, true_min, true_min_path, assigned_arcs_cost = get_results_analysis(p, graph, warm_start, penalty, agent_ix, relaxed, alpha)
#    num_fible_solns = sum([item[1] for item in fible_solns])
#    offset= num_fible_solns*assigned_arcs_cost
#    true_obj_val = float(true_min + assigned_arcs_cost)
#    numerator = (float(avg_fible_obj_val + offset) - true_obj_val)/float(num_fible_solns)
#    Rel_err = numerator/float(true_obj_val)
#    Rel_errors.append(Rel_err)        
#
#Rel_errors_pruned = []
#p_vals_rel_errs=list(zip(p_vals, Rel_errors))
#for item in p_vals_rel_errs:
#    if item[1]<0:
#        continue
#    else:
#        Rel_errors_pruned.append(item)
#
#x=[item[0] for item in Rel_errors_pruned]
#y=[item[1] for item in Rel_errors_pruned]
#
#file_name_Rel_errors_pruned = 'demand_graph_'+graph+'/Rel_errors_pruned_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'.pickle'
#
#with open(file_name_Rel_errors_pruned, 'wb') as f:
#    cloudpickle.dump(Rel_errors_pruned, f)
#
#
## #### penalty=100
#
## In[ ]:
#
#
#import main_maep_demand_graph
#import numpy as np
#import matplotlib.pyplot as plt
#
#graph='8_4_1_non_homo'
#warm_start = False
#penalty = 100
#agent_ix = 0
#relaxed = True
#p_vals = [1, 2, 3, 5, 10]
#Rel_errors = []
#for p in p_vals:
#    counts, fible_solns, avg_fible_obj_val, true_min, true_min_path, assigned_arcs_cost = get_results_analysis(p, graph, warm_start, penalty, agent_ix, relaxed, alpha)
#    num_fible_solns = sum([item[1] for item in fible_solns])
#    offset= num_fible_solns*assigned_arcs_cost
#    true_obj_val = float(true_min + assigned_arcs_cost)
#    numerator = (float(avg_fible_obj_val + offset) - true_obj_val)/float(num_fible_solns)
#    Rel_err = numerator/float(true_obj_val)
#    Rel_errors.append(Rel_err)                
#
#Rel_errors_pruned = []
#p_vals_rel_errs=list(zip(p_vals, Rel_errors))
#for item in p_vals_rel_errs:
#    if item[1]<0:
#        continue
#    else:
#        Rel_errors_pruned.append(item)
#
#x=[item[0] for item in Rel_errors_pruned]
#y=[item[1] for item in Rel_errors_pruned]
#
#file_name_Rel_errors_pruned = 'demand_graph_'+graph+'/Rel_errors_pruned_p='+str(p)+'_'+str(graph)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'.pickle'
#
#with open(file_name_Rel_errors_pruned, 'wb') as f:
#    cloudpickle.dump(Rel_errors_pruned, f)



