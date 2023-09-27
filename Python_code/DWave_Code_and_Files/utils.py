# utility methods go in this file

import numpy as np
import pyomo.environ as pe
import generate_constraints_clcctm as gen_constr
import generate_objective_function_clcctm as gen_obj
import scipy.io as sp_io

def setup_model_nominal(graph):
  # transorm the graph
  graph = transform_graph(graph)
  num_nodes = len(graph.nodes)
  num_edges = len(graph.edges)

  m = pe.ConcreteModel()
  m.graph = graph
  m.num_nodes = num_nodes
  m.num_edges = num_edges

  m.del_component('P')
  m.add_component('P', pe.Param(mutable=True, within=pe.Reals, initialize=3))
  P = pe.value(m.P)

  m.del_component('T')
  m.add_component('T', pe.Param(mutable=True, within=pe.Reals, initialize=3))
  T = pe.value(m.T)

  def r_matrix_init(m, i, t):
    r_matrix = np.array([[1,1,1]]) # hard-coded for now for one vertex
    # r_matrix = np.repmat([[1,1,1]],num_nodes,axis=0) # hard-coded for now for one vertex
    return r_matrix[i, t]

  m.del_component('r_matrix')
  m.add_component('r_matrix', pe.Param(range(num_nodes), range(T), mutable=True, initialize=r_matrix_init) 

  def d_matrix_init(m, i, j):
    d_matrix = np.array([[1,1,1], [1,1,1], [1,1,1]]) # hard-coded for now for one vertex
    return d_matrix[i, j]

  m.del_component('d_matrix')
  m.add_component('d_matrix', pe.Param(range(num_nodes), range(num_nodes), mutable=True, initialize=d_matrix_init) 


