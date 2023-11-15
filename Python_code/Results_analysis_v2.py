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
#import main_maep_demand_graph


# In[ ]:


# import results_analysis_demand_graph


# In[5]:


# from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
# from qiskit import Aer, execute
# from qiskit.circuit import Parameter
# from QAOA_MAEP_0_demand_graph import *
from results_analysis_demand_graph import *


# In[1]:


# import main_maep_demand_graph


# In[3]:
def get_graph(G_str):
    with open('G_'+G_str+'.pickle', 'rb') as file:
      graph=cloudpickle.load(file)
    return graph
  

def plot_agent_tts(solutions_dict):
    import numpy as np
    import matplotlib.pyplot as plt
    agent_tts_dict = {}
    for atuple in solutions_dict.items():
        agent_tts_dict[str(atuple[0])] = atuple[1]['elapsed_time']
        
    agents = list(agent_tts_dict.keys())
    tts = list(agent_tts_dict.values())

    fig = plt.figure(figsize = (10, 5))

    # creating the bar plot
    plt.bar(agents, tts, color ='maroon',
            width = 0.4)

    plt.xlabel("Agent")
    plt.ylabel("Time to solve (seconds) ")
    plt.title("Time to solve (seconds) for each agent")
    plt.show()


# In[4]:


def plot_agent_preproc_time(solutions_dict):
    import numpy as np
    import matplotlib.pyplot as plt
    agent_tts_dict = {}
    for atuple in solutions_dict.items():
        agent_tts_dict[str(atuple[0])] = atuple[1]['elapsed_preproc_time']
        
    agents = list(agent_tts_dict.keys())
    tts = list(agent_tts_dict.values())

    fig = plt.figure(figsize = (10, 5))

    # creating the bar plot
    plt.bar(agents, tts, color ='maroon',
            width = 0.4)

    plt.xlabel("Agent")
    plt.ylabel("Pre-proc Time (seconds) ")
    plt.title("Pre-proc Time (seconds) for each agent")
    plt.show()


# In[5]:


def get_num_nodes_red_graph(graph_str, agent_ix):
    subgraph_agent_j = load_subgraph_agent_j(graph_str, agent_ix)
    num_nodes_red_graph = len(subgraph_agent_j.nodes)
    return num_nodes_red_graph
        


# In[6]:


def load_subgraph_agent_j(graph_str, agent_ix):
    directory = 'demand_graph_'+graph_str+'/'
    with open(directory+'subgraph_agent_j_agent_ix='+str(agent_ix)+'.pickle', 'rb') as file:
        subgraph_agent_j = cloudpickle.load(file)
    return subgraph_agent_j
        


# In[7]:


def plot_agent_nodes_in_reduced_graph(graph_str,solutions_dict):
    import numpy as np
    import matplotlib.pyplot as plt
    agent_tts_dict = {}
    for atuple in solutions_dict.items():
        num_nodes_red_graph = get_num_nodes_red_graph(graph_str,atuple[0])
        agent_tts_dict[str(atuple[0])] = num_nodes_red_graph
        
    agents = list(agent_tts_dict.keys())
    tts = list(agent_tts_dict.values())

    fig = plt.figure(figsize = (10, 5))

    # creating the bar plot
    plt.bar(agents, tts, color ='green',
            width = 0.4)

    plt.xlabel("Agent")
    plt.ylabel("Nodes in Reduced Graph")
    plt.title("Nodes in Reduced Graph for each agent")
    plt.show()


# In[8]:


def plot_agent_error(solutions_dict):
    import numpy as np
    import matplotlib.pyplot as plt
    agent_tts_dict = {}
    for atuple in solutions_dict.items():
        agent_tts_dict[str(atuple[0])] = atuple[1]['route_cost'] - atuple[1]['true_min']
        
    agents = list(agent_tts_dict.keys())
    tts = list(agent_tts_dict.values())

    fig = plt.figure(figsize = (10, 5))

    # creating the bar plot
    plt.bar(agents, tts, color ='g',
            width = 0.4)

    plt.xlabel("Agent")
    plt.ylabel("Error for the reduced graph subproblem")
    plt.title("Error for each agent")
    plt.show()


# In[9]:


def plot_agent_total_path_cost(solutions_dict):
    import numpy as np
    import matplotlib.pyplot as plt
    agent_tts_dict = {}
    for atuple in solutions_dict.items():
        try:
            agent_tts_dict[str(atuple[0])] = atuple[1]['route_cost'] + atuple[1]['agent_arcs_cost']
        except:
            pass
        
    agents = list(agent_tts_dict.keys())
    tts = list(agent_tts_dict.values())

    fig = plt.figure(figsize = (10, 5))

    # creating the bar plot
    plt.bar(agents, tts, color ='blue',
            width = 0.4)

    plt.xlabel("Agent")
    plt.ylabel("Total path cost in Complete graph")
    plt.title("Total path cost for each agent")
    plt.show()


# In[10]:


def get_max_difference(solutions_dict):
    all_vals = [solutions_dict[i]['route_cost'] + solutions_dict[i]['agent_arcs_cost'] for i in solutions_dict.keys()]
    max_val = max(all_vals)
    min_val = min(all_vals)
    return max_val-min_val

def get_objective_value(solutions_dict):
    try:
      return  max([item[1]['total_cost'] for item in solutions_dict.items() if item[0] not in ('elapsed_time', 'elapsed_preproc_time')])
    except:
      return  max([item[1]['route_cost'] + item[1]['agent_arcs_cost'] for item in solutions_dict.items() if item[0] not in ('elapsed_time', 'elapsed_preproc_time')])


def get_results(graph_str, sample, capacity_restriction=False, assignment=False, redoversized=True, capacitated=False):
  multi_max_cut = False
  worst_case = False
  solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized, capacitated=capacitated, sample=sample)
  # plot_agent_total_path_cost(solutions_dict)
  print('objective is ', get_objective_value(solutions_dict))
  print('elapsed time was ', solutions_dict['elapsed_time'])
  objective = get_objective_value(solutions_dict)
  elapsed_time = solutions_dict['elapsed_time']
  return  objective, elapsed_time

def get_avg_results(graph_str, capacity_restriction=False, assignment=False, redoversized=True, capacitated=False):
  running_sum_objective = 0
  running_sum_time = 0
  for i in range(10):
    objective, elapsed_time = get_results(graph_str, i, capacity_restriction=capacity_restriction, assignment=assignment, redoversized=redoversized, capacitated=capacitated)
    running_sum_objective +=objective
    running_sum_time +=elapsed_time
  avg_objective = float(running_sum_objective)/10
  avg_time = float(running_sum_time)/10
  return avg_objective, avg_time

# In[ ]:
graphs=['30_60_5', '100_2000_20', '200_2000_50']
a_bs=['1_5']
a_v_b_vs=['10_50','40_50','10_500']
for graph in graphs:
  for a_b in a_bs:
    for a_v_b_v in a_v_b_vs:
      graph_str = graph+'_'+a_b+'_'+a_v_b_v
      print('graph is '+ graph_str)
      # Reduced Graph
      capacity_restriction=True
      assignment=False
      redoversized=True
      capacitated=False
      avg_objective, avg_time = get_avg_results(graph_str, capacity_restriction=capacity_restriction, assignment=assignment, redoversized=redoversized, capacitated=capacitated)
      print(avg_objective, avg_time)
      ## Capacity Restriction
      #capacity_restriction=True
      #assignment=False
      #redoversized=True
      #print('Capacity_Restriction - MCF:')
      #solutions_dict = get_results(graph_str, capacity_restriction, assignment, redoversized)
  
      ## Capacity Restriction Assignment
      #capacity_restriction=True
      #assignment=True
      #redoversized=True
      #print('Capacity_Restriction - Assignment:')
      #try:
      #  solutions_dict = get_results(graph_str, capacity_restriction, assignment, redoversized)
      #except:
      #  print('no solutions_dict available ')
  
      print('\n')

