# utility methods go in this file

import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import networkx as nx
import itertools

#def setup_model_nominal():
#  # transorm the graph
#  # graph = transform_graph(graph)
#  # num_nodes = len(graph.nodes)
#  # num_edges = len(graph.edges)
#
#  m = pe.ConcreteModel()
#  #m.graph = graph
#  #m.num_nodes = num_nodes
#  #m.num_edges = num_edges
#
#  m.del_component('P')
#  m.add_component('P', pe.Param(mutable=True, within=pe.Reals, initialize=3))
#  P = pe.value(m.P)
#
#  m.del_component('T')
#  m.add_component('T', pe.Param(mutable=True, within=pe.Reals, initialize=3))
#  T = pe.value(m.T)
#
#  def r_matrix_init(m, i, t):
#    r_matrix = np.array([[1,1,1]]) # hard-coded for now for one vertex
#    # r_matrix = np.repmat([[1,1,1]],num_nodes,axis=0) # hard-coded for now for one vertex
#    return r_matrix[i, t]
#
#  m.del_component('r_matrix')
#  m.add_component('r_matrix', pe.Param(range(num_nodes), range(T), mutable=True, initialize=r_matrix_init)) 
#
#  def d_matrix_init(m, i, j):
#    d_matrix = np.array([[1,1,1], [1,1,1], [1,1,1]]) # hard-coded for now for one vertex
#    return d_matrix[i, j]
#
#  m.del_component('d_matrix')
#  m.add_component('d_matrix', pe.Param(range(num_nodes), range(num_nodes), mutable=True, initialize=d_matrix_init))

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

  m.del_component('P')
  m.add_component('P', pe.Param(mutable=True, within=pe.Reals, initialize=3))
  P = pe.value(m.P)

  m.del_component('T')
  m.add_component('T', pe.Param(mutable=True, within=pe.Reals, initialize=3))
  T = pe.value(m.T)

  def r_matrix_init(m, i, t):
    r_matrix = np.array([[1,1], [0,1], [1,0], [1,0]]) # hard-coded for now for one vertex
    # r_matrix = np.repmat([[1,1,1]],num_nodes,axis=0) # hard-coded for now for one vertex
    return r_matrix[i, t]

  m.del_component('r_matrix')
  m.add_component('r_matrix', pe.Param(range(num_nodes), range(num_types), mutable=True, initialize=r_matrix_init))

  def d_matrix_init(m, i, j):
    d_matrix = np.array([[1,0,1,2], [2,1,2,1], [1,2,1,1], [1,2,1,1]]) # hard-coded for now for one vertex
    return d_matrix[i, j]

  m.del_component('d_matrix')
  m.add_component('d_matrix', pe.Param(range(num_nodes), range(num_nodes), mutable=True, initialize=d_matrix_init))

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

# transformed graph example

