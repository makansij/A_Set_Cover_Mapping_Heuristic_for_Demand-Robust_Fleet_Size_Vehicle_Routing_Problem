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
# from results_analysis_demand_graph import *


# In[1]:


# import main_maep_demand_graph


# In[3]:
def get_graph(G_str):
    with open('G_'+G_str+'.pickle', 'rb') as file:
      graph=cloudpickle.load(file)
    return graph
  
def get_solutions_dict(G_str, capacity_restriction, multi_max_cut, worst_case, assignment, redoversized):
    graph=get_graph(G_str)
    directory = 'demand_graph_'+G_str+'/'
    with open(directory+'solutions_dict_capacity_restriction='+str(capacity_restriction)+'_multi_max_cut='+str(multi_max_cut)+'_worst_case='+str(worst_case)+'_assignment='+str(assignment)+'_redoversized='+str(redoversized)+'.pickle', 'rb') as file_:
      solutions_dict = cloudpickle.load(file_)                                                           
    return solutions_dict                                                                                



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


# In[ ]:

# Reduced Graph
graph_str='30_60_5_1_5_40_50'
capacity_restriction = False
multi_max_cut = False
worst_case = False
assignment = False
redoversized = False
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])
import pdb
pdb.set_trace()

# In[ ]:


# CR - MCF
graph_str='30_60_5'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = False
redoversized = True
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])


# In[ ]:


# CR - Assignment
graph_str='30_60_5'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = True
redoversized = True
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])

import pdb
pdb.set_trace()
# ### graph 30_60_5_new

# In[ ]:



# ### graph 100_2000_20

# In[ ]:


# Reduced Graph
graph_str='100_2000_20'
capacity_restriction = False
multi_max_cut = False
worst_case = False
assignment = False
redoversized = False
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])


# In[ ]:


# CR - MCF
graph_str='100_2000_20'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = False
redoversized = True
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])


# In[ ]:


# CR - Assignment
graph_str='100_2000_20'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = True
redoversized = True
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])


# ## Graph imbalance 4

# In[ ]:


# Reduced Graph
graph_str='imbalanced_4'
capacity_restriction = False
multi_max_cut = False
worst_case = False
assignment = False
redoversized = False
solutions_dict_RG = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
# print(solutions_dict['elapsed_time'])


# In[ ]:


# CR - MCF
graph_str='imbalanced_4'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = False
redoversized = False
solutions_dict_MCF = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
# print(solutions_dict['elapsed_time'])


# In[ ]:


# CR - Reduce_Oversized
graph_str='imbalanced_4'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = False
redoversized = True
solutions_dict_RO = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
# print(solutions_dict['elapsed_time'])


# ## Graph 200_2000_50

# In[ ]:


# Reduced Graph
graph_str='200_2000_50'
capacity_restriction = False
multi_max_cut = False
worst_case = False
assignment = False
redoversized = False
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])


# In[ ]:


# CR - MCF
graph_str='200_2000_50'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = False
redoversized = True
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])


# In[ ]:


# CR - MCF
graph_str='200_2000_50'
capacity_restriction = True
multi_max_cut = False
worst_case = False
assignment = True
redoversized = True
solutions_dict = get_solutions_dict(graph_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
# plot_agent_total_path_cost(solutions_dict)
print(get_objective_value(solutions_dict))
print(solutions_dict['elapsed_time'])


# ## Time to solution

# In[ ]:


def get_meta_solutions_dict(G_str):
    meta_solutions_dict = {}
    # CR - Reduce_Oversized
    capacity_restriction = False
    multi_max_cut = False
    worst_case = False
    assignment = False
    redoversized = False
    heuristics = ['RG', 'CR', 'CR-RO']
    for heuristic in heuristics:
        if heuristic=='RG':
            solutions_dict = get_solutions_dict(G_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
        elif heuristic=='CR':
            capacity_restriction = True
            solutions_dict = get_solutions_dict(G_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
            capacity_restriction = False
        elif heuristic=='CR-RO':
            capacity_restriction = True
            redoversized = True
            solutions_dict = get_solutions_dict(G_str, capacity_restriction=capacity_restriction, multi_max_cut=multi_max_cut, worst_case=worst_case, assignment=assignment, redoversized=redoversized)
            capacity_restriction = False
            redoversized = False
        meta_solutions_dict[heuristic] = solutions_dict
    return meta_solutions_dict


# In[ ]:


def get_times(meta_solutions_dict):
    times_dict = {}
    for key,value in meta_solutions_dict.items():
        if key=='RG':
            solutions_dict = meta_solutions_dict[key]
            times = [solutions_dict[ix]['elapsed_preproc_time'] + solutions_dict[ix]['elapsed_time'] for ix in solutions_dict.keys()]
            elapsed_time = max(times)
        elif key=='CR':
            solutions_dict = meta_solutions_dict[key]
            elapsed_time = solutions_dict['elapsed_time'] + solutions_dict['elapsed_preproc_time']
        elif key=='CR-RO':
            solutions_dict = meta_solutions_dict[key]
            elapsed_time = solutions_dict['elapsed_time'] + solutions_dict['elapsed_preproc_time']
        times_dict[key] = elapsed_time
    return times_dict
        


# In[ ]:


def get_objective_values(meta_solutions_dict):
    objective_values_dict = {}
    for key,value in meta_solutions_dict.items():
        if key=='RG':
            solutions_dict = meta_solutions_dict[key]
            costs = [solutions_dict[ix]['route_cost'] + solutions_dict[ix]['agent_arcs_cost'] for ix in solutions_dict.keys()]
            max_cost = max(costs)
        elif key=='CR' or key=='CR-RO':
            solutions_dict = meta_solutions_dict[key]
            keys=[key for key in solutions_dict.keys() if not any([key=='elapsed_time', key=='elapsed_preproc_time'])]
            costs = [solutions_dict[ix]['total_cost'] for ix in keys]
            max_cost = max(costs)
        objective_values_dict[key] = max_cost
    return objective_values_dict
        


# In[ ]:


meta_solutions_dict = get_meta_solutions_dict('realistic')
print(get_times(meta_solutions_dict))
print(get_objective_values(meta_solutions_dict))


# In[ ]:


meta_solutions_dict = get_meta_solutions_dict('30_60_5')
print(get_times(meta_solutions_dict))
print(get_objective_values(meta_solutions_dict))


# In[ ]:


meta_solutions_dict = get_meta_solutions_dict('30_60_5_new')
print(get_times(meta_solutions_dict))
print(get_objective_values(meta_solutions_dict)) 


# In[ ]:


meta_solutions_dict = get_meta_solutions_dict('21_17_3_1_2_2_3')
print(get_times(meta_solutions_dict))
print(get_objective_values(meta_solutions_dict)) 


# In[ ]:


meta_solutions_dict = get_meta_solutions_dict('21_17_3_1_3_3_5')
print(get_times(meta_solutions_dict))
print(get_objective_values(meta_solutions_dict))


# In[ ]:


# nx.draw(subgraph_agent_j, with_labels=True)


# ## Plots comparing classical and quantum 

# In[ ]:


solutions_dict


# In[ ]:


def plot_agent_tts_comparison(solutions_dict):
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


# In[ ]:


solutions_dict_8_4_1_non_homo=get_solutions_dict('8_4_1_non_homo')


# In[ ]:


solutions_dict_8_4_1_non_homo


# In[ ]:


# def create_classical_solutions_dict():
#     pass
    


# In[ ]:


graphs=['8_4_1_non_homo', '16_8_1_non_homo', '32_16_1_non_homo', '8_4_2_non_homo', 'realistic', '30_60_5', '100_2000_20']
graph_display_names=['8-4-1', '16-8-1', '32-16-1', '8-4-2', '27-31-8', '30-60-5', '100-2000-20'] #, '100_2000_20']


# In[ ]:


classical_solutions_dict_8_4_1_non_homo={0:{'obj_fn_val':15, 'elapsed_time':0.1}}
classical_solutions_dict_16_8_1_non_homo={0:{'obj_fn_val':37, 'elapsed_time':0.1}}
classical_solutions_dict_32_16_1_non_homo={0:{'obj_fn_val':71, 'elapsed_time':0.1}}
classical_solutions_dict_8_4_2_non_homo={0:{'obj_fn_val':5, 'elapsed_time':0.1}, 1:{'obj_fn_val':6, 'elapsed_time':0.1}}
classical_solutions_dict_realistic={0: {'obj_fn_val': 38, 'elapsed_time': 0.1},
1: {'obj_fn_val': 3 , 'elapsed_time': 0.1},
2: {'obj_fn_val': 22, 'elapsed_time': 0.1},
3: {'obj_fn_val': 15, 'elapsed_time': 0.1},
4: {'obj_fn_val': 13, 'elapsed_time': 0.1},
5: {'obj_fn_val': 16, 'elapsed_time': 0.1},
6: {'obj_fn_val': 26, 'elapsed_time': 0.1},
7: {'obj_fn_val': 97, 'elapsed_time': 0.1}}
classical_solutions_dict_30_60_5={0: {'obj_fn_val': 55, 'elapsed_time': 2},
 1: {'obj_fn_val': 54, 'elapsed_time': 2},
 2: {'obj_fn_val': 86, 'elapsed_time': 2},
 3: {'obj_fn_val': 50, 'elapsed_time': 2},
 4: {'obj_fn_val': 71, 'elapsed_time': 2}}
classical_solutions_dict_100_2000_20={0: {'obj_fn_val': 1250, 'elapsed_time': 300},
 1: {'obj_fn_val': 1250, 'elapsed_time': 300},
 2: {'obj_fn_val': 1250, 'elapsed_time': 300},
 3: {'obj_fn_val': 1250, 'elapsed_time': 300},
 4: {'obj_fn_val': 1250, 'elapsed_time': 300},
 5: {'obj_fn_val': 1250, 'elapsed_time': 300},
 6: {'obj_fn_val': 1250, 'elapsed_time': 300},
 7: {'obj_fn_val': 1250, 'elapsed_time': 300},
 8: {'obj_fn_val': 1250, 'elapsed_time': 300},
 9: {'obj_fn_val': 1250, 'elapsed_time': 300},
 10: {'obj_fn_val': 1250, 'elapsed_time': 300},
 11: {'obj_fn_val': 1250, 'elapsed_time': 300},
 12: {'obj_fn_val': 1250, 'elapsed_time': 300},
 13: {'obj_fn_val': 1250, 'elapsed_time': 300},
 14: {'obj_fn_val': 1250, 'elapsed_time': 300},
 15: {'obj_fn_val': 1250, 'elapsed_time': 300},
 16: {'obj_fn_val': 1250, 'elapsed_time': 300},
 17: {'obj_fn_val': 1250, 'elapsed_time': 300},
 18: {'obj_fn_val': 1250, 'elapsed_time': 300},
 19: {'obj_fn_val': 1250, 'elapsed_time': 300}}


# In[ ]:


classical_solutions_dicts={}
for graph_str in graphs:
    new_classical_solutions_dict = eval('classical_solutions_dict_'+graph_str)
    classical_solutions_dicts[graph_str]=new_classical_solutions_dict


# In[ ]:


def get_elapsed_times(classical_solutions_dict, solutions_dict):
    # for now, just use first agent
    classical_time = classical_solutions_dict[0]['elapsed_time']
    quantum_time = max([solutions_dict[agent_ix]['elapsed_preproc_time']+solutions_dict[agent_ix]['elapsed_time'] for agent_ix in solutions_dict.keys()])
    return classical_time, quantum_time


# In[ ]:


def get_max_difference(solutions_dict):
    all_vals = [solutions_dict[i]['route_cost'] + solutions_dict[i]['agent_arcs_cost'] for i in solutions_dict.keys()]
    max_val = max(all_vals)
    min_val = min(all_vals)
    return max_val-min_val


# In[ ]:


def get_max_agent_burdens(classical_solutions_dict, solutions_dict):
    # for now, just use first agent
    try:
#         classical_max_burden = max([classical_solutions_dict[ix]['obj_fn_val'] for ix in classical_solutions_dict.keys()])
        burdens = []
        for ix in classical_solutions_dict.keys():
            burdens.append(classical_solutions_dict[ix]['obj_fn_val'])
        classical_max_burden = max(burdens)
        all_vals = [solutions_dict[i]['route_cost'] + solutions_dict[i]['agent_arcs_cost'] for i in solutions_dict.keys()]
        quantum_max_burden = max(all_vals)
    except:
        import pdb
        pdb.set_trace()
    return classical_max_burden, quantum_max_burden


# In[ ]:


def get_comparison_tts_dict(classical_solutions_dicts, graphs):
    comparison_tts_dict={}
    classical_data=[]
    quantum_data=[]
    for graph_str in graphs:
        solutions_dict = get_solutions_dict(graph_str) 
        classical_solutions_dict = classical_solutions_dicts[graph_str]
        elapsed_times = get_elapsed_times(classical_solutions_dict, solutions_dict)
        classical_time = elapsed_times[0]
        quantum_time = np.round(float(elapsed_times[1]), decimals=1)
        classical_data.append(classical_time)
        quantum_data.append(quantum_time)
    comparison_tts_dict['Classical TTS (sec)'] = classical_data
    comparison_tts_dict['Quantum TTS (sec)'] = quantum_data
    return comparison_tts_dict


# In[ ]:


# classical_solutions_dicts['8_4_1_non_homo'][]


# In[ ]:


comparison_tts_dict = get_comparison_tts_dict(classical_solutions_dicts, graphs)


# In[ ]:


comparison_tts_dict


# In[ ]:


import matplotlib.pyplot as plt
import numpy as np

# graphs=['8_4_1_non_homo', '16_8_1_non_homo', '32_16_1_non_homo']
comparison_tts_dict = get_comparison_tts_dict(classical_solutions_dicts, graphs)

# x = np.arange(len(species))  # the label locations
x = np.arange(len(graphs))  # the label locations
width = 0.25  # the width of the bars
multiplier = 0

fig, ax = plt.subplots(layout='constrained')

for attribute, measurement in comparison_tts_dict.items():
    offset = width * multiplier
    rects = ax.bar(x + offset, measurement, width, label=attribute)
    ax.bar_label(rects, padding=10)
    multiplier += 1

# Add some text for labels, title and custom x-axis tick labels, etc.
ax.set_ylabel('Time to Solution (sec)')
ax.set_title('Time to Solution for various Graph Sizes')
ax.set_yscale('log')
ax.set_xticks(x + width, graph_display_names)
ax.set_xlabel('Graphs (V-E-m) - In order of increasing complexity')
ax.legend(loc='upper left')
y_upper = max(comparison_tts_dict['Classical TTS (sec)'] + comparison_tts_dict['Quantum TTS (sec)'])
ax.set_ylim(0, y_upper*2.6)

plt.show()


# In[ ]:


solutions_dict=get_solutions_dict('30_60_5')
classical_solutions_dict = classical_solutions_dict_30_60_5
classical_max_burden, quantum_max_burden = get_max_agent_burdens(classical_solutions_dict, solutions_dict)


# In[ ]:


# create data
x = np.arange(len(graphs))
classical_ys = []
quantum_ys = []
for graph_str in graphs:
    solutions_dict = get_solutions_dict(graph_str) 
    classical_solutions_dict = classical_solutions_dicts[graph_str]
    classical_max_burden, quantum_max_burden = get_max_agent_burdens(classical_solutions_dict, solutions_dict)
    classical_ys.append(classical_max_burden)
    quantum_ys.append(quantum_max_burden)
    
# y1 = [34, 56, 12, 89, 67]
# y2 = [12, 56, 78, 45, 90]
y1 = classical_ys
y2 = quantum_ys

width = 0.2
  
# plot data in grouped manner of bar type
plt.bar(x-0.2, y1, width, color='blue')
plt.bar(x, y2, width, color='red')
plt.xticks(x, graph_display_names)
plt.xlabel("Graphs (V-E-m) - In order of increasing complexity")
plt.ylabel("Max Agent Burden")
plt.yscale('log',base=10) 
plt.title('Max Agent Burden for various Graph Sizes')
plt.legend(['Classical Max Agent Burden', 'Quantum Max Agent Burden'])
plt.show()


# ### Pareto Front 

# In[ ]:


import matplotlib.pyplot as plt
from matplotlib.pyplot import text

memory = [1e6, 536e6, 2**64] # 20, 30, 40, 50, 60, 70, 80, 90, 100]
num_qubits = [16, 25, 64]
fig=plt.figure()
ax=fig.add_axes([0,0,1,1])
ax.scatter(num_qubits, memory, color='r')
# ax.scatter(grades_range, boys_grades, color='b')

n = ['8-4-1', '10-5-1', '16-8-1']

# fig, ax = plt.subplots()
# ax.scatter(num_qubits, memory)

for i, txt in enumerate(n):
    ax.annotate(txt, (num_qubits[i], memory[i]))

# for i, x in enumerate(sample_dates):
text(65, 10e8, "Max Num Qubit", rotation=0, verticalalignment='center')
text(30, 10e12, "Max User Memory", rotation=0, verticalalignment='center')


num_qubits_limit=63
mem_limit=200e9
# vline
plt.vlines(x=num_qubits_limit, ymin=0, ymax=mem_limit, colors='green', ls=':', lw=2, label='vline_single - partial height')
plt.hlines(y=mem_limit, xmin=0, xmax=num_qubits_limit, colors='green', ls=':', lw=2, label='vline_single - partial height')
plt.yscale('log',base=10) 
plt.xlim([0, 80])
plt.ylim([0, 10**19.8])
# ax.set_ylim([0,80]) 


ax.set_xlabel('Number of Qubits')
ax.set_ylabel('Memory Req\'d (MB)')
ax.set_title('Quantum Simulation Resource Requirements')
plt.show()


# In[ ]:




