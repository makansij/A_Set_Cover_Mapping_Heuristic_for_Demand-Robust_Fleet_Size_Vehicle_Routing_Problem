# utility methods go in this file

import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import networkx as nx
import itertools
import pandas as pd
import functools
import dimod
from pyqubo import Array, Placeholder, Constraint
import generate_constraints_arc_based_dwave_pruned_cqm as gen_constr
import generate_constraints_arc_based_milp as gen_constr_arc_based_milp
import build_sets

def get_distance_matrix(time_table, distance_matrix_graph):
    distance_matrix = np.zeros((len(time_table['id'].values), len(time_table['id'].values)))
    for i,val1 in enumerate(time_table['id'].values):
        for j,val2 in enumerate(time_table['id'].values):
            distance_matrix[i,j] = distance_matrix_graph[val1,val2]
    return distance_matrix

def get_time_table_from_model(model):
    r_matrix = extract_values_into_matrix(model.r_matrix, model.num_nodes, model.num_types)
    m,n = np.shape(r_matrix)
    time_table = pd.DataFrame({'e_i': [0.0]+[elm.value for elm in list(model.a_matrix.values())],
             'l_i': [np.inf]+[elm.value for elm in list(model.b_matrix.values())],
             'type': [[1.0]*model.num_types]+[r_matrix[i] for i in range(m)],
             's_i': [0.0]+[elm.value for elm in list(model.s_matrix.values())]})
    return time_table

def get_time_table_from_model_scenario_0():
    time_table = pd.DataFrame({'e_i': [0, 0, 1, 4.5, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 5, 4, np.inf],
             'type': [[1,1], [1,1], [0,1], [1,0], [1,0], [1,1]],
             's_i': [0, 1, 1, 1, 1, 0]})

    distance_matrix = np.array([[0,0,1,0,2,0], [1,1,0,1,2,1], [2,2,1,2,1,2], [1,1,2,1,1,1], [1,1,2,1,1,1], [0,0,1,0,2,0]])
    return time_table, distance_matrix

def get_time_table_from_model_scenario_1():
    time_table = pd.DataFrame({'e_i': [0.0, 0.0, 1.0, 1.0, 2.0, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 1.5, 2.5, 4.0, np.inf],
             'type': [[1.0, 1.0],[1.0, 0.0],[0.0, 1.0],[0.0, 1.0],[0.0, 1.0],[1.0, 0.0], [1.0, 1.0]],
             's_i': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]})
    distance_matrix = np.array([[0,0,0,1,1,2,0], [1,1,1,0,0,2,1], [1,1,1,0,0,2,1], [2,2,2,1,1,1,2], [2,2,2,1,1,1,2], [1,1,1,2,2,1,1], [0,0,0,1,1,2,0]]) 
    return time_table, distance_matrix

def get_time_table_example_2_4_scenario_0():
    time_table = pd.DataFrame({'e_i': [0, 0, 1, 4.5, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 5, 4, np.inf],
             'type': [[1.0, 1.0, 1.0, 1.0],[1.0, 1.0, 1.0, 0.0],[0.0, 1.0, 1.0, 1.0],[1.0, 1.0,  0.0, 1.0],[1.0, 0.0, 0.0, 1.0], [1.0, 1.0, 1.0, 1.0]],
             's_i': [0, 1, 1, 1, 1, 0]})

    distance_matrix = np.array([[0,0,1,0,2,0], [1,1,0,1,2,1], [2,2,1,2,1,2], [1,1,2,1,1,1], [1,1,2,1,1,1], [0,0,1,0,2,0]])
    return time_table, distance_matrix

def get_time_table_example_2_4_scenario_1():
    time_table = pd.DataFrame({'e_i': [0.0, 0.0, 1.0, 1.0, 2.0, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 1.5, 2.5, 4.0, np.inf],
             'type': [[1.0, 1.0, 1.0, 1.0],[0.0, 1.0, 1.0, 0.0],[0.0, 1.0, 0.0, 1.0],[0.0, 1.0,  0.0, 1.0],[1.0, 0.0, 0.0, 1.0],[0.0, 0.0, 0.0, 1.0], [1.0, 1.0, 1.0, 1.0]],
             's_i': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]})
    distance_matrix = np.array([[0,0,0,1,1,2,0], [1,1,1,0,0,2,1], [1,1,1,0,0,2,1], [2,2,2,1,1,1,2], [2,2,2,1,1,1,2], [1,1,1,2,2,1,1], [0,0,0,1,1,2,0]]) 
    cost_matrix = np.array([[1.0, 1.0, 1.0, 1.0]])
    return time_table, distance_matrix

def get_time_table_example_5_2_scenario_0():
    time_table = pd.DataFrame({'e_i': [0, 0, 1, 4.5, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 5, 4, np.inf],
             'type': [[1,1], [1,1], [0,1], [1,0], [1,0], [1,1]],
             's_i': [0, 1, 1, 1, 1, 0]})

    distance_matrix = np.array([[0,0,1,0,2,0], [1,1,0,1,2,1], [2,2,1,2,1,2], [1,1,2,1,1,1], [1,1,2,1,1,1], [0,0,1,0,2,0]])
    return time_table, distance_matrix

def get_time_table_example_5_2_scenario_1():
    time_table = pd.DataFrame({'e_i': [0.0, 0.0, 1.0, 1.0, 2.0, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 1.5, 2.5, 4.0, np.inf],
             'type': [[1.0, 1.0],[1.0, 0.0],[0.0, 1.0],[0.0, 1.0],[0.0, 1.0],[1.0, 0.0], [1.0, 1.0]],
             's_i': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]})
    distance_matrix = np.array([[0,0,0,1,1,2,0], [1,1,1,0,0,2,1], [1,1,1,0,0,2,1], [2,2,2,1,1,1,2], [2,2,2,1,1,1,2], [1,1,1,2,2,1,1], [0,0,0,1,1,2,0]]) 
    return time_table, distance_matrix


def get_time_table_example_5_2_scenario_2():
    time_table = pd.DataFrame({'e_i': [0.0, 3.0, 2.0, 0.0],
             'l_i': [np.inf, 3.5, 2.5, np.inf],
             'type': [[1.0, 1.0],[1.0, 0.0], [1.0, 1.0], [1.0, 1.0]],
             's_i': [0.0, 3.0, 3.0, 0.0]})
    distance_matrix = np.array([[0.0,2.0,2,0], [1,2,2,1], [0,2,2,0], [0,2,2,0]]) 
    return time_table, distance_matrix

#def get_time_table_example_5_2_scenario_2():
#    time_table = pd.DataFrame({'e_i': [0.0, 3.0, 3.0, 1.0, 2.0, 0.0],
#             'l_i': [np.inf, 3.5, 3.5, 1.5, 2.5, np.inf],
#             'type': [[1.0, 1.0],[1.0, 0.0],[0.0, 1.0],[0.0, 1.0],[1.0, 1.0], [1.0, 1.0]],
#             's_i': [0.0, 3.0, 1.0, 5.0, 3.0, 0.0]})
#    distance_matrix = np.array([[0,2,2,1,2,0], [1,2,2,0,2,1], [2,1,1,1,1,2], [1,1,1,2,1,1], [0,2,2,1,2,0], [0,2,2,1,2,0]]) 
#    return time_table, distance_matrix

def get_time_table_example_2_2_5_exclusive_scenario_0():
    time_table = pd.DataFrame({'e_i': [0, 0, 1, 2.5, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 3.0, 4, np.inf],
             'type': [[1,1], [1,0], [0,1], [1,0], [1,0], [1,1]],
             's_i': [0, 1, 1, 1, 1, 0]})

    distance_matrix = np.array([[0,0,1,0,2,0], [1,1,0,1,2,1], [2,2,1,2,1,2], [1,1,2,1,1,1], [1,1,2,1,1,1], [0,0,1,0,2,0]])
    return time_table, distance_matrix

def get_time_table_example_2_2_5_exclusive_scenario_1():
    time_table = pd.DataFrame({'e_i': [0.0, 0.0, 1.0, 1.0, 1.0, 2.0, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 1.5, 1.5, 3.0, np.inf],
             'type': [[1.0, 1.0],[0.0, 1.0],[0.0, 1.0],[0.0, 1.0],[0.0, 1.0],[0.0, 1.0], [1.0, 1.0]],
             's_i': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]})
    distance_matrix = np.array([[0,0,0,1,1,2,0], [1,1,1,0,0,2,1], [1,1,1,0,0,2,1], [2,2,2,1,1,1,2], [2,2,2,1,1,1,2], [1,1,1,2,2,1,1], [0,0,0,1,1,2,0]]) 
    return time_table, distance_matrix

def get_time_table_example_2_3_5_exclusive_scenario_0():
    time_table = pd.DataFrame({'e_i': [0, 0, 1, 2.5, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 3.0, 4, np.inf],
             'type': [[1,1,1], [1,0,0], [0,0,1], [1,0,0], [0,1,0], [1,1,1]],
             's_i': [0, 1, 1, 1, 1, 0]})

    distance_matrix = np.array([[0,0,1,0,2,0], [1,1,0,1,2,1], [2,2,1,2,1,2], [1,1,2,1,1,1], [1,1,2,1,1,1], [0,0,1,0,2,0]])
    return time_table, distance_matrix

def get_time_table_example_2_3_5_exclusive_scenario_1():
    time_table = pd.DataFrame({'e_i': [0.0, 0.0, 1.0, 1.0, 1.0, 2.0, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 1.5, 1.5, 3.0, np.inf],
             'type': [[1,1,1], [1,0,0], [0,0,1], [1,0,0], [0,1,0], [1,0,0], [1,1,1]],
             's_i': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]})
    distance_matrix = np.array([[0,0,0,1,1,2,0], [1,1,1,0,0,2,1], [1,1,1,0,0,2,1], [2,2,2,1,1,1,2], [2,2,2,1,1,1,2], [1,1,1,2,2,1,1], [0,0,0,1,1,2,0]]) 
    return time_table, distance_matrix

# ======= Example 2_2_10_exclusive
def get_example_2_2_10_exclusive():
    def get_time_table_example_2_2_10_exclusive_scenario_0():
        time_table = pd.DataFrame({'id': [0, 1,1,2,2,2,2,3,3,4,4,5],
                           'e_i': [0, 1, 2, 3, 4, 4.5, 3, 4.5, 3.5, 5.0, 1.0, 0.0],
         'l_i': [np.inf, 1.5, 2.5, 4.5, 6.5, 6.0, 6.0, 5.0, 4.0, 6.0, 2.0, np.inf],
         'type': [[1,1], [1,0], [0,1], [0,1], [0,1], [0,1], [0,1], [1,0], [1,0], [0,1], [0,1], [1,1]],
         's_i': [0, 1, 1, 2,2,2,2,2,2, 3, 3,0]})
        distance_matrix = get_distance_matrix(time_table, distance_matrix_2_2_10_exclusive)
        return time_table, distance_matrix
    
    def get_time_table_example_2_2_10_exclusive_scenario_1():
        time_table = pd.DataFrame({'id': [0, 1,1,2,2,2,2,3,3,4,4,5],
                           'e_i': [0, 1, 2, 3, 4, 4.5, 3, 2.5, 3.5, 2.0, 1.0, 0.0],
         'l_i': [np.inf, 1.5, 2.5, 4.5, 6.5, 6.0, 6.0, 5.0, 4.0, 3.0, 2.0, np.inf],
         'type': [[1,1], [1,0], [0,1], [1,0], [0,1], [1,0], [1,0], [0,1], [1,0], [0,1], [0,1], [1,1]],
         's_i': [0, 1, 1, 1, 2,2,2,2,2, 3, 3,0]})
    
        distance_matrix = get_distance_matrix(time_table, distance_matrix_2_2_10_exclusive)
        return time_table, distance_matrix
    
    distance_matrix_2_2_10_exclusive = np.array([[0,1,3,2,1,0],
                           [1,0,1,2,3,1],
                           [3,1,0,1,1,3],
                           [2,2,1,0,2,2],
                           [2,3,1,2,0,2],
                           [0,1,3,2,1,0]])
    T=2
    P=3
    scenarios=[0, 1]

    time_tables = []
    distance_matrices = []

    for scenario_ix in scenarios:
        time_table, distance_matrix = eval('get_time_table_example_2_2_10_exclusive_scenario_'+str(scenario_ix)+'()')
        time_tables.append(time_table)
        distance_matrices.append(distance_matrix)

    distance_matrix = get_distance_matrix(time_table, distance_matrix_2_2_10_exclusive)

    return time_tables, distance_matrices, T, P


# ======= Example 2_2_5
def get_time_table_example_2_2_5_mixed_scenario_0():
    time_table = pd.DataFrame({'e_i': [0, 0, 1, 4.5, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 5, 4, np.inf],
             'type': [[1,1], [1,1], [0,1], [1,0], [1,1], [1,1]],
             's_i': [0, 1, 1, 1, 1, 0]})

    distance_matrix = np.array([[0,0,1,0,2,0], [1,1,0,1,2,1], [2,2,1,2,1,2], [1,1,2,1,1,1], [1,1,2,1,1,1], [0,0,1,0,2,0]])
    return time_table, distance_matrix

def get_time_table_example_2_2_5_mixed_scenario_1():
    time_table = pd.DataFrame({'e_i': [0.0, 0.0, 1.0, 1.0, 2.0, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 1.5, 2.5, 4.0, np.inf],
             'type': [[1.0, 1.0],[1.0, 0.0],[1.0, 1.0],[1.0, 1.0],[1.0, 1.0],[1.0, 0.0], [1.0, 1.0]],
             's_i': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]})
    distance_matrix = np.array([[0,0,0,1,1,2,0], [1,1,1,0,0,2,1], [1,1,1,0,0,2,1], [2,2,2,1,1,1,2], [2,2,2,1,1,1,2], [1,1,1,2,2,1,1], [0,0,0,1,1,2,0]])
    return time_table, distance_matrix

# ======= Example 2_2_5_2
def get_time_table_example_2_2_5_2_mixed_scenario_0():
    time_table = pd.DataFrame({'e_i': [0, 0, 1, 4.5, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 5, 4, np.inf],
             'type': [[1,1], [1,0], [0,1], [1,0], [1,1], [1,1]],
             's_i': [0, 1, 1, 1, 1, 0]})

    distance_matrix = np.array([[0,0,1,0,2,0], [1,1,0,1,2,1], [2,2,1,2,1,2], [1,1,2,1,1,1], [1,1,2,1,1,1], [0,0,1,0,2,0]])
    return time_table, distance_matrix

def get_time_table_example_2_2_5_2_mixed_scenario_1():
    time_table = pd.DataFrame({'e_i': [0.0, 0.0, 1.0, 1.0, 2.0, 3.5, 0.0],
             'l_i': [np.inf, 0.5, 1.5, 1.5, 2.5, 4.0, np.inf],
             'type': [[1.0, 1.0],[1.0, 0.0],[1.0, 1.0],[0.0, 1.0],[1.0, 1.0],[1.0, 0.0], [1.0, 1.0]],
             's_i': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0]})
    distance_matrix = np.array([[0,0,0,1,1,2,0], [1,1,1,0,0,2,1], [1,1,1,0,0,2,1], [2,2,2,1,1,1,2], [2,2,2,1,1,1,2], [1,1,1,2,2,1,1], [0,0,0,1,1,2,0]])
    return time_table, distance_matrix

def powerset(iterable):
    "powerset([1,2,3]) --> () (1,) (2,) (3,) (1,2) (1,3) (2,3) (1,2,3)"
    s = list(iterable)
    return itertools.chain.from_iterable(itertools.combinations(s, r) for r in range(len(s)+1))

def setup_model_nominal():
  # transorm the graph
  # graph = transform_graph(graph)
  # num_nodes = len(graph.nodes)
  # num_edges = len(graph.edges)

  m = pe.ConcreteModel()
  #m.graph = graph
  m.num_nodes = 4
  m.num_types = 2
  #m.num_edges = num_edges
  m.M = 1000

  m.del_component('P')
  m.del_component('P_index')
  m.add_component('P', pe.Param(mutable=True, within=pe.Reals, initialize=3))
  P = pe.value(m.P)

  m.del_component('T_index')
  m.add_component('T', pe.Param(mutable=True, within=pe.Reals, initialize=m.num_types))
  T = pe.value(m.T)

  def r_matrix_init(m, i, t):
    # compatibility matrix
    r_matrix = np.array([[1,1], [1,1], [0,1], [1,0], [1,0], [1,1]]) 
    return r_matrix[i, t]

  m.del_component('r_matrix')
  m.del_component('r_matrix_index')
  m.add_component('r_matrix', pe.Param(range(m.num_nodes+2), range(m.num_types), mutable=True, initialize=r_matrix_init))

  def a_matrix_init(m, j):
    # start of time window
    a_matrix = np.array([[0, 0, 1, 4.5, 3.5, 0.0]]) # hard-coded for now for one vertex
    return a_matrix[0, j]

  m.del_component('a_matrix')
  m.del_component('a_matrix_index')
  m.add_component('a_matrix', pe.Param(range(m.num_nodes + 2), mutable=True, initialize=a_matrix_init))

  def b_matrix_init(m, j):
    # end of time window
    b_matrix = np.array([[np.inf, 0.5, 1.5, 5, 4, np.inf]]) # hard-coded for now for one vertex
    return b_matrix[0, j]

  m.del_component('b_matrix')
  m.del_component('b_matrix_index')
  m.add_component('b_matrix', pe.Param(range(m.num_nodes + 2), mutable=True, initialize=b_matrix_init))

  def d_matrix_init(m, i, j): 
    # travel times in transformed graph
    d_matrix = np.array([[1,0,1,2], [2,1,2,1], [1,2,1,1], [1,2,1,1]]) # hard-coded for now
    return d_matrix[i, j]

  m.del_component('d_matrix')
  m.del_component('d_matrix_index')
  m.add_component('d_matrix', pe.Param(range(m.num_nodes), range(m.num_nodes), mutable=True, initialize=d_matrix_init))

  def distance_matrix_init(m, i, j): 
    # travel times in transformed graph, plus depot and final depot
    distance_matrix = np.array([[0,0,1,0,3], [1,1,0,1,2], [3,2,1,2,1], [1,1,2,1,1], [1,1,2,1,1]]) # hard-coded for now
    return distance_matrix[i, j]

  m.del_component('distance_matrix')
  m.del_component('distance_matrix_index')
  m.add_component('distance_matrix', pe.Param(range(m.num_nodes + 1), range(m.num_nodes + 1), mutable=True, initialize=distance_matrix_init))

  m.S = list(powerset(list(range(1, m.num_nodes+1))))

  def s_matrix_init(m, i):
    # service times
    s_matrix = np.array([[0, 1,1,1,1, 0]]) # hard-coded for now for one vertex
    return s_matrix[0, i]

  m.del_component('s_matrix')
  m.del_component('s_matrix_index')
  m.add_component('s_matrix', pe.Param(range(m.num_nodes + 2), mutable=True, initialize=s_matrix_init))

  def c_matrix_init(m, t):
    # costs
    c_matrix = np.array([[1,1]]) # hard-coded for now for 2 types
    return c_matrix[0, t]

  m.del_component('c_matrix')
  m.del_component('c_matrix_index')
  m.add_component('c_matrix', pe.Param(range(m.num_types), mutable=True, initialize=c_matrix_init))

  # add variables x and t
  def x_init(m, t, p, i, j):
    x = np.zeros((m.T.value, m.P.value, (m.num_nodes+2), (m.num_nodes+2)))
    return x[t, p, i, j]

  m.del_component('x')
  m.del_component('x_index')
  # add an index for the depot
  m.add_component('x', pe.Var(range(m.T.value), range(m.P.value), range(m.num_nodes + 2), range(m.num_nodes + 2),  initialize=x_init, within=pe.Binary))

  def t_init(m, t, p, i):
      t_arr = np.zeros((m.T.value, m.P.value, m.num_nodes + 2))
      return t_arr[t, p, i]

  m.del_component('t')
  m.del_component('t_index')
  # add an index for the depot
  m.add_component('t', pe.Var(range(m.T.value), range(m.P.value), range(m.num_nodes + 2), initialize=t_init, within=pe.NonNegativeReals))

  return m

def graph_transformation(graph):
  pass 

demand_graph = nx.MultiDiGraph()

# demand graph data
# the order of these must be consistent with the edges they correspond to
compatibility_list = [('A','B',), ('A','B',)]
time_windows_arr = np.array([[0,0.5],[1,1.5]])
edges_list = [(0,1), (0,1)]
weights_list = [1,1]

demand_graph.add_edges_from(edges_list)

required_arc_dict=dict(zip(demand_graph.edges, [1]*len(demand_graph.edges)))
compatibility_arc_dict=dict(zip(demand_graph.edges, compatibility_list))
time_windows_arc_dict=dict(zip(demand_graph.edges, time_windows_arr))
weights_dict=dict(zip(demand_graph.edges, weights_list))

nx.set_edge_attributes(demand_graph, required_arc_dict, 'required_flag')
nx.set_edge_attributes(demand_graph, compatibility_arc_dict, 'compatibility_tuple')
nx.set_edge_attributes(demand_graph, time_windows_arc_dict, 'time_windows_arr')
nx.set_edge_attributes(demand_graph, weights_dict, 'weight')

def get_complete_graph(demand_graph):

    ### demand graph should be a directed multigraph, then we just add arcs to it as needed
    # add an arc in each direction for each pair of vertices, mark it required = 0

    V = len(demand_graph.nodes)        
    complete_graph_arcs = list(itertools.permutations(list(range(V)), 2))
    for arc in complete_graph_arcs:
        arc_dupes = [elm for elm in list(demand_graph.edges) if elm[:2]==(arc[0],arc[1],)]
        arc_ix = len(arc_dupes)
        demand_graph.add_edges_from([arc])
        required_arc_dict = {arc+(arc_ix,):0} 
        nx.set_edge_attributes(demand_graph, required_arc_dict, 'required_flag')
    return demand_graph


def extract_values_into_array(param):
    params_array = [extract_values(param, ix) for ix in param._index_set]
    return params_array
    
def extract_values(param, ix):
    param_ix = pe.value(param[ix])
    return param_ix 
  
def extract_values_2d(param, ix, ix_2):
    param_val = pe.value(param[ix, ix_2])
    return param_val
  
def extract_values_into_matrix(param, row_dim, col_dim):
    param_matrix = np.zeros((row_dim, col_dim)) 
    for row_col in list(param._index_set):
        param_matrix[row_col] = param[row_col].value
    return param_matrix

def setup_model_demand_robust_weighted_set_cover():
  m = pe.ConcreteModel()
  m.num_sets = 3
  m.num_scenarios = 3
  m.num_elements = 5
  
  S_sets = [[1,2],
          [3,5],
          [4,5]]
  #m.S_sets = S_sets

  def S_init(m, j):
      # end of time window
      return S_sets[j]
 
  m.del_component('S')
  m.del_component('S_index')
  m.add_component('S', pe.Param(range(m.num_sets), mutable=True, initialize=S_init))

  
  m.del_component('U')
  m.del_component('U_index')
  m.U = pe.Set(initialize=[1,2,3,4,5])
  
  A_1 = [1,2,3]
  A_2 = [5]
  A_3 = [4]
  A = [[1,2,3], [5], [4]]
  m.A = A
  max_num_elements = max([len(A_set) for A_set in A])
  
  m.del_component('z')
  m.del_component('z_index')
  m.add_component('z', pe.Var(initialize=2.0, within=pe.Reals))
  
  def x_init(m, k, s): 
  #     x = np.zeros((range(1 + m.num_scenarios), range(m.num_sets)))
      return 0
  
  m.del_component('x')
  m.del_component('x_index')
  m.add_component('x', pe.Var(range(1 + m.num_scenarios), range(m.num_sets), initialize=x_init, within=pe.Binary))
  
  def c_0_init(s):
      # first stage costs for all scenarios are 1
      return 1
  
  m.del_component('c_0')
  m.del_component('c_0_index')
  m.add_component('c_0', pe.Param(range(m.num_sets), mutable=True, initialize=c_0_init))
  
  def sigma_init(s):
      # inflation factor for all scenarios is 2.0
      return 2
  
  m.del_component('sigma')
  m.del_component('sigma_index')
  m.add_component('sigma', pe.Param(range(m.num_sets), mutable=True, initialize=sigma_init))
  
  return m  

def setup_model_demand_robust_weighted_set_cover_2_2(S_sets, universe, time_tables, entry_to_id_dict):
  # 2_2 means 2-scenarios and 2-types
  # sanity check that all time_tables have the same length in "types" column
  lengths = []
  for time_table in time_tables:
    if len(set([len(time_table.type[x]) for x in range(len(time_table))]))!=1:
      print('number of types in all columns should be the same')
      assert False
    else:
      length = list(set([len(time_table.type[x]) for x in range(len(time_table))]))[0]
      lengths.append(length)
  if len(set(lengths))!=1:
    print('number of types in all time_tables should be the same')
    assert False
  m = pe.ConcreteModel()
  m.num_sets = len(S_sets)
  m.num_types = len(time_tables[0].type[0])
  m.num_scenarios = len(time_tables)
  m.num_elements = len(universe)

  def S_init(m, j):
      return S_sets[j]
 
  m.del_component('S')
  m.del_component('S_index')
  m.add_component('S', pe.Param(range(m.num_sets), mutable=True, initialize=S_init))

  m.del_component('U')
  m.del_component('U_index')
  m.U = pe.Set(initialize=universe)
  
  A = [[atuple[1] for atuple in entry_to_id_dict.items() if atuple[0][0]==scenario_ix] for scenario_ix in range(m.num_scenarios)]
  m.A = A
  max_num_elements = max([len(A_set) for A_set in A])
  
  m.del_component('z')
  m.del_component('z_index')
  m.add_component('z', pe.Var(initialize=2.0, within=pe.Reals))
 
  def x_init(m, k, s): 
  #     x = np.zeros((range(1 + m.num_scenarios), range(m.num_sets)))
      return 0
  
  m.del_component('x')
  m.del_component('x_index')
  m.add_component('x', pe.Var(range(1 + m.num_scenarios), range(m.num_sets), initialize=x_init, within=pe.Binary))
  
  def c_0_init(s):
      # first stage costs for all scenarios and all types is 1
      return 1
 
  m.del_component('c_0')
  m.del_component('c_0_index')
  m.add_component('c_0', pe.Param(range(m.num_sets), mutable=True, initialize=c_0_init))
  
  def sigma_init(s):
      # inflation factor for all scenarios is 2.0
      return 2
  
  m.del_component('sigma')
  m.del_component('sigma_index')
  m.add_component('sigma', pe.Param(range(m.num_scenarios), mutable=True, initialize=sigma_init))
  
  return m

def setup_model_demand_robust_weighted_set_cover_dwave(S_sets, universe, time_tables, entry_to_id_dict):
  # 2_2 means 2-scenarios and 2-types
  # sanity check that all time_tables have the same length in "types" column
  lengths = []
  for time_table in time_tables:
    if len(set([len(time_table.type[x]) for x in range(len(time_table))]))!=1:
      print('number of types in all columns should be the same')
      assert False
    else:
      length = list(set([len(time_table.type[x]) for x in range(len(time_table))]))[0]
      lengths.append(length)
  if len(set(lengths))!=1:
    print('number of types in all time_tables should be the same')
    assert False
  cqm_model = dimod.ConstrainedQuadraticModel()
  cqm_model.num_sets = len(S_sets)
  cqm_model.num_types = len(time_tables[0].type[0])
  cqm_model.num_scenarios = len(time_tables)
  cqm_model.num_elements = len(universe)

  cqm_model.S = S_sets
  cqm_model.U = universe
  
  A = [[atuple[1] for atuple in entry_to_id_dict.items() if atuple[0][0]==scenario_ix] for scenario_ix in range(cqm_model.num_scenarios)]
  cqm_model.A = A
  max_num_elements = max([len(A_set) for A_set in A])
  
  cqm_model.z = dimod.Real('z')
 
  # create binary variables
  for k in range(cqm_model.num_scenarios+1):
      for s in range(cqm_model.num_sets):
          var_name_string='x_'+str(k)+'_'+str(s)
          exec_string = 'cqm_model.x_'+str(k)+'_'+str(s)+ '=dimod.Binary(\''+var_name_string+'\')'
          exec(exec_string)
   
  for s in range(cqm_model.num_sets):
      exec_string = 'cqm_model.c_0_'+str(s)+ '=1'
      exec(exec_string)
    
  cqm_model.sigma = 2
  return cqm_model

#def setup_model_weighted_set_cover(first_stage, second_stage, model, k):
#  m = pe.ConcreteModel()
#  S_sets = [atuple[1] for atuple in second_stage]
#  first_stage_sets = [atuple[1] for atuple in first_stage]
#
#  A_set = set(model.A[k])
#  second_stage_elements_set = set(functools.reduce(lambda x,y: x+y, S_sets))
#  first_stage_elements_set = set(functools.reduce(lambda x,y: x+y, first_stage_sets))
#  universe = list(A_set.difference(first_stage_elements_set))
#
#  S_set_indices=[atuple[0] for atuple in second_stage]
#  m.num_sets = len(S_sets)
#
#  m.num_elements = len(universe)
#  #m.S_sets = S_sets
#
#  def S_init(m, j):
#      # end of time window
#      return S_sets[j]
#  
#  m.del_component('S')
#  m.del_component('S_index')
#  m.add_component('S', pe.Param(range(m.num_sets), mutable=True, initialize=S_init))
#
#  
#  m.del_component('U')
#  m.del_component('U_index')
#  m.U = pe.Set(initialize=universe)
#  
#  
#  def x_init(m, s): 
#  #     x = np.zeros((range(1 + m.num_scenarios), range(m.num_sets)))
#      return 0
#  
#  m.del_component('x')
#  m.del_component('x_index')
#  m.add_component('x', pe.Var(range(m.num_sets), initialize=x_init, within=pe.Binary))
#  
#  def c_0_init(m, s):
#      # costs for each set in *second stage*
#      original_model_s_index = S_set_indices[s]
#      return model.c_0[original_model_s_index].value*model.sigma[original_model_s_index].value
#  
#  m.del_component('c_0')
#  m.del_component('c_0_index')
#  m.add_component('c_0', pe.Param(range(m.num_sets), mutable=True, initialize=c_0_init))
#  
#  # generate_constraints  
#  def coverage_rule(m, e): 
#      # The way to read this is:
#      # Every element must be covered at least once
#      # For each element in the universe, sum over the sets containing it and ensure >= 1.
#      elm = m.U.at(e)
#      sum_list = []
#      for s in range(m.num_sets):
#          S = m.S[s].value
#          if elm in S:
#              sum_list.append(m.x[s]) 
#      return pe.quicksum(sum_list) >= 1
#
#  def generate_constraint_coverage(m):
#      m.del_component('coverage_constraint')
#      m.del_component('coverage_constraint_index')
#      m.add_component('coverage_constraint', pe.Constraint(range(1, m.num_elements + 1), rule = coverage_rule))
#      return m
#
#  m = generate_constraint_coverage(m)
#
#  def generate_objective(m):
#    sum_list = []
#    for s in range(m.num_sets):
#      original_model_s_index = S_set_indices[s]
#      weight = model.sigma[original_model_s_index].value
#      sum_list.append(weight*m.x[s])
#
#    objective_fn_expression = pe.quicksum(sum_list)
#    m.del_component('objective_fn_expression')
#    m.add_component('objective_fn_expression', pe.Objective(expr = objective_fn_expression, sense = pe.minimize))
#    return m
#
#  m = generate_objective(m)
#  return m  


def setup_model_milp_DRFSMARPTWCC(time_tables, distance_matrices, T, P):
  assert(len(time_tables)==len(distance_matrices))
  # transorm the graph
  m = pe.ConcreteModel()
  m.num_types = T
  m.num_scenarios = len(time_tables)
  m.num_stages = 2
  m.M = 1000

  m.scenarios = {}
  for scenario_ix in range(m.num_scenarios):
    m.scenarios[scenario_ix] = {}
    m.scenarios[scenario_ix]['time_table'] = time_tables[scenario_ix] 
    m.scenarios[scenario_ix]['distance_matrix'] = distance_matrices[scenario_ix] 
    m.scenarios[scenario_ix]['vertex_powerset'] = list(powerset(list(range(1, len(m.scenarios[scenario_ix]['time_table']) - 1))))
    m.scenarios[scenario_ix]['c_0'] = 1.0
    m.scenarios[scenario_ix]['sigma'] = 2.0

  m.max_num_subsets = max([len(m.scenarios[k]['vertex_powerset']) for k in range(m.num_scenarios)])
  m.max_num_entries = max([len(m.scenarios[k]['time_table']) for k in range(m.num_scenarios)])
  
  # generate vertex subsets of the customer vertices for each scenario

  m.del_component('P')
  m.del_component('P_index')
  m.add_component('P', pe.Param(mutable=True, within=pe.Reals, initialize=P))
  P = pe.value(m.P)

  m.del_component('T_index')
  m.add_component('T', pe.Param(mutable=True, within=pe.Reals, initialize=m.num_types))
  T = pe.value(m.T)

  def r_matrix_init(m, k, i, t):
    # compatibility matrix
    time_table_k = m.scenarios[k]['time_table']
    if i >= len(time_table_k):
      return pe.Constraint.Skip
    else:
      types = time_table_k.loc[i].type
      return types[t]

  m.del_component('r_matrix')
  m.del_component('r_matrix_index')
  m.add_component('r_matrix', pe.Param(range(m.num_scenarios), range(m.max_num_entries), range(m.num_types), mutable=True, initialize = r_matrix_init))


  # add variables x, y, and t
  def y_init(m, t, p):
    return 0.0

  m.del_component('y')
  m.del_component('y_index')
  m.add_component('y', pe.Var(range(m.T.value), range(m.P.value), initialize=y_init, within=pe.Binary))

  def x_init(m, s, k, t, p, i, j):
    x = np.zeros((m.num_stages, m.num_scenarios, m.T.value, m.P.value, (m.max_num_entries), (m.max_num_entries)))
    return x[s, k, t, p, i, j]

  m.del_component('x')
  m.del_component('x_index')
  m.add_component('x', pe.Var(range(m.num_stages), range(m.num_scenarios),  range(m.T.value), range(m.P.value), range(m.max_num_entries), range(m.max_num_entries),  initialize=x_init, within=pe.Binary))

  def t_init(m, s, k, t, p, i):
    return 0.0

  m.del_component('t')
  m.del_component('t_index')
  m.add_component('t', pe.Var(range(m.num_stages), range(m.num_scenarios),  range(m.T.value), range(m.P.value), range(m.max_num_entries), initialize=t_init, within=pe.NonNegativeReals))

  m.del_component('z')
  m.del_component('z_index')
  m.add_component('z', pe.Var(initialize=2.0, within=pe.NonNegativeReals))

  return m

def get_time_values(time_table):
  # assign exactly one time value per time window
  time_values = [0]
  covered_list = []
  for i, (s_i, e_i, l_i) in enumerate(zip(time_table.s_i.values, time_table.e_i.values, time_table.l_i.values)):
    if i in covered_list:
      continue
    if e_i + s_i == 0.0:
      continue
    time_values.extend([e_i + s_i])
    for j, (s_j, e_j, l_j) in enumerate(zip(time_table.s_i.values,time_table.e_i.values, time_table.l_i.values)):
      if i==j:
        continue
      if all([e_i+s_i <= l_j+s_j, e_i+s_i >= e_j+s_j]):
        covered_list.append(j)
  time_values.extend([np.inf])
        
  return sorted(time_values)

#def get_time_values(time_table):
#  # assign one time value per time window
#  time_values = [0]
#  for s_i, e_i, l_i in zip(time_table.s_i.values,time_table.e_i.values, time_table.l_i.values):
#  #for s_i, e_i in zip(time_table.s_i.values,time_table.e_i.values):
#      #time_values.update([e_i])
#      if e_i + s_i in time_values:
#        continue
#      else:
#        time_values.extend([e_i + s_i])
#      #time_values.update([l_i + s_i])
#  time_values.extend([np.inf])
#    
#  return list(time_values)

def setup_model_arc_based(time_table, distance_matrix):
  m = pe.ConcreteModel()
  m.distance_matrix = distance_matrix
  m.time_table = time_table
  m.time_values = get_time_values(time_table)
  m.num_time_values = len(m.time_values)
  m.num_customers = len(time_table)-2

  # add variables x
  def x_init(m,i,s,j,t):
    x = np.zeros((m.num_customers+2, m.num_time_values, m.num_customers+2, m.num_time_values))
    return x[i,s,j,t]

  m.del_component('x')
  m.del_component('x_index')
  m.add_component('x', pe.Var(range(m.num_customers+2), range(m.num_time_values), range(m.num_customers+2), range(m.num_time_values),  initialize=x_init, within=pe.Binary))

  return m

class BQM_Arc_Based:
    
    def __init__(self, time_table, distance_matrix):
        self.distance_matrix = distance_matrix
        self.time_table = time_table
        self.time_values = get_time_values(time_table)
        self.num_time_values = len(self.time_values)
        self.num_customers = len(time_table)-2
        self.x = Array.create('c', (self.num_customers+2, self.num_time_values, self.num_customers+2, self.num_time_values), 'BINARY')
 
def setup_model_arc_based_dwave(time_table, distance_matrix):
    bqm_arc_based_model = BQM_Arc_Based(time_table, distance_matrix)

    #bqm_model = dimod.BinaryQuadraticModel({}, {}, 0, 'BINARY')
    #bqm_model.distance_matrix = distance_matrix
    #bqm_model.time_table = time_table
    #bqm_model.time_values = get_time_values(time_table)
    #bqm_model.num_time_values = len(bqm_model.time_values)
    #bqm_model.num_customers = len(time_table)-2
    return bqm_arc_based_model

def setup_model_arc_based_dwave_cqm(time_table, distance_matrix):
    cqm_model = dimod.ConstrainedQuadraticModel()
    cqm_model.distance_matrix = distance_matrix
    cqm_model.time_table = time_table
    cqm_model.time_values = get_time_values(time_table)
    cqm_model.num_time_values = len(cqm_model.time_values)
    cqm_model.num_customers = len(time_table)-2
  
    # create binary variables
    for i in range(cqm_model.num_customers+2):
        for s_ix in range(cqm_model.num_time_values):
            for j in range(cqm_model.num_customers+2):
                for t_ix in  range(cqm_model.num_time_values):
                    if gen_constr.is_fixed(cqm_model, i, s_ix, j, t_ix):
                        continue
                    var_name_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)
                    exec_string = 'cqm_model.' + var_name_string + '=dimod.Binary(\''+var_name_string+'\')'
                    exec(exec_string)
                        
    return cqm_model

def setup_model_arc_based_milp(time_table, distance_matrix):
    model = pe.ConcreteModel()
    model.distance_matrix = distance_matrix
    model.time_table = time_table
    model.time_values = get_time_values(time_table)
    model.num_time_values = len(model.time_values)
    model.num_customers = len(time_table)-2

    # create binary variables
    for i in range(model.num_customers+2):
        for s_ix in range(model.num_time_values):
            for j in range(model.num_customers+2):
                for t_ix in  range(model.num_time_values):
                    if gen_constr_arc_based_milp.is_fixed(model, i, s_ix, j, t_ix):
                        continue
                    var_name_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)
                    exec_string = 'model.' + var_name_string + '=pe.Var(within=pe.Binary)'
                    exec(exec_string)
                        
    return model

def setup_model_weighted_set_cover(mp, routes, k):
  m = pe.ConcreteModel()
  m.num_types = mp.num_types
  timetable = mp.timetables[k]
  universe, entry_to_id_dict, id_to_entry_dict, scenario_ix_to_set_dict = build_sets.generate_U([timetable])
  S_sets, types_routes_tuples = get_types_routes_tuples_and_S_sets(routes)
  m.S_sets = S_sets
  m.types_routes_tuples = types_routes_tuples
    
  # S_sets, weights, set_ix_to_weight_dict = get_set_ix_to_weight_dict(routes)
    
  m.num_sets = len(S_sets)
  m.num_elements = len(universe)

  def S_init(m, j):
      return S_sets[j]

  m.del_component('S')
  m.del_component('S_index')
  m.add_component('S', pe.Param(range(m.num_sets), mutable=True, initialize=S_init))

  m.del_component('U')
  m.del_component('U_index')
  m.U = pe.Set(initialize=universe)

  def x_init(m, s):
      return 0

  m.del_component('x')
  m.del_component('x_index')
  m.add_component('x', pe.Var(range(m.num_sets), initialize=x_init, within=pe.Binary))

  def w_init(m, s):
    type_route_tuple = types_routes_tuples[s]
    type_ix = type_route_tuple[0]
    weight = mp.dual[mp.coverage_constraint_agent_supply[k,type_ix]]
    return weight

  m.del_component('w')
  m.del_component('w_index')
  m.add_component('w', pe.Param(range(m.num_sets), mutable=True, initialize=w_init))

  return m

def get_types_routes_tuples_and_S_sets(routes):
    routes_sorted = sorted(routes.items())
    S_sets = []
    types_routes_tuples = []
    for atuple in routes_sorted:
        type_ix = atuple[0]
        routes = atuple[1]
        for ix,route in enumerate(routes):
            S_sets.append(route)
            types_routes_tuples.append((type_ix,ix))
    return S_sets, types_routes_tuples

def setup_fsvrptw(time_table, distance_matrix):
  m = pe.ConcreteModel()
  m.distance_matrix = distance_matrix
  m.time_table = time_table
  m.num_agents = 10
  m.num_customers = len(time_table)-2
  m.M = 1000
  
  # add variables x
  def x_init(m,k,i,j):
    x = np.zeros((m.num_agents, m.num_customers+2, m.num_customers+2))
    return x[k,i,j]
      
  m.del_component('x')
  m.del_component('x_index')
  m.add_component('x', pe.Var(range(m.num_agents), range(m.num_customers+2), range(m.num_customers+2), initialize=x_init, within=pe.Binary))

  # add variables t
  def t_init(m,k,i):
    t = np.zeros((m.num_agents, m.num_customers+2))
    return t[k,i]
      
  m.del_component('t')
  m.del_component('t_index')
  m.add_component('t', pe.Var(range(m.num_agents), range(m.num_customers+2), initialize=t_init, within=pe.NonNegativeReals))
  
  return m

def get_time_to_solution(sampleset, s=0.99):
    return np.inf

def setup_bqm(time_table, distance_matrix):
    bqm = dimod.BinaryQuadraticModel("BINARY")
    bqm.distance_matrix = distance_matrix
    bqm.time_table = time_table
    bqm.time_values = get_time_values(time_table)
    bqm.num_time_values = len(bqm.time_values)
    bqm.num_customers = len(time_table)-2

    return bqm

# ====== getting rid of the old BQM since we don't use the "dictionary" or "from_qubo" approach anymore =====
#def setup_bqm(time_table, distance_matrix):
#    bqm = BinaryQuadraticModel.from_qubo({})
#    bqm.distance_matrix = distance_matrix
#    bqm.time_table = time_table
#    bqm.time_values = utils.get_time_values(time_table)
#    bqm.num_time_values = len(self.time_values)
#    bqm.num_customers = len(time_table)-2
#
#    # prune variables in beginning 
#    somelists = [
#        range(bqm_dict.num_customers + 2),
#        range(bqm_dict.num_time_values),
#        range(bqm_dict.num_customers + 2),
#        range(bqm_dict.num_time_values),
#    ]
#
#    unfiltered_tuples = itertools.product(*somelists)
#    filtered_tuples = filter(lambda x: not gen_constr.is_fixed(bqm,*x), unfiltered_tuples)
#    bqm.filtered_tuples = filtered_tuples    
#    bqm.tuple_to_ix_dict, bqm.ix_to_tuple_dict = get_tuple_to_ix_mappings(filtered_tuples) 
#    return bqm

def get_tuple_to_ix_mappings(filtered_tuples):
    tuple_to_ix_dict = dict(zip(filtered_tuples,range(len(filtered_tuples))))
    ix_to_tuple_dict = dict(zip(range(len(filtered_tuples)), filtered_tuples))
    return tuple_to_ix_dict, ix_to_tuple_dict

def get_first_feasible_solution(cqm_model, sampleset):
    no_feasible_sample_found_flag=True
    for curr_sampleset in sampleset.data():
        if len(list(filter(lambda atuple: atuple[1]==1.0, cqm_model.iter_violations(curr_sampleset.sample))))==0:
            no_feasible_sample_found_flag=False       
            break
    if no_feasible_sample_found_flag:
        print('no feasible sample was found, returning the one with lowest energy')
        curr_sampleset = sampleset.first
    return curr_sampleset

# dummy
