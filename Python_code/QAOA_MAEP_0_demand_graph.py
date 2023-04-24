#!/usr/bin/env python
# coding: utf-8

# In[9]:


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
import argparse

# In[52]:

from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from main_maep_demand_graph import *

# ### Set up circuit for agent subgraph
def qc_full_graph(G_full):
    num_arcs = len(G_full.edges)

    num_qubits = num_arcs
    num_classical = num_qubits
    qc = QuantumCircuit(num_qubits, num_classical)
    qc.num_classical = num_classical
    return qc


def get_s_t_ix(s_t_tuples, s, t):
    for ix,s_t in enumerate(s_t_tuples):
      if all([s_t[0] == s,  s_t[1] == t]):
        return ix
    print('invalid s,t index: s='+str(s)+', t=' + str(t))
         
def append_x_term(qc, q1, beta):
    qc.rx(beta, q1)
    return qc

def get_mixer_operator_circuit(qc, beta):
    for n in range(qc.num_qubits):
        qc = append_x_term(qc, n, beta)
    return qc

def get_cost_operator_circuit(qc, G_full, gamma):
    sparse_pauli_H1 = get_H1_vehicle_routing(qc, G_full, gamma)
    origin_dest=G_full.origin_destination_tuples[0]
    origin=origin_dest[0]
    dest=origin_dest[1]
    if origin==dest:
      sparse_pauli_H3v = get_H3v_vehicle_routing(qc, G_full, gamma)
      sparse_pauli_H3vi = get_H3vi_vehicle_routing(qc, G_full, gamma)
      sparse_pauli_H3vii = get_H3vii_vehicle_routing(qc, G_full, gamma)
 
      # Here we can add penalties for the different constraints
      sparse_pauli_result = G_full.penalty*(sparse_pauli_H3v + sparse_pauli_H3vi + sparse_pauli_H3vii)

    else:
      sparse_pauli_H3i = get_H3i_vehicle_routing(qc, G_full, gamma)
      sparse_pauli_H3ii = get_H3ii_vehicle_routing(qc, G_full, gamma)
      sparse_pauli_H3v = get_H3v_vehicle_routing(qc, G_full, gamma)
      sparse_pauli_H3vi = get_H3vi_vehicle_routing(qc, G_full, gamma)
      sparse_pauli_H3vii = get_H3vii_vehicle_routing(qc, G_full, gamma)

      # Here we can add penalties for the different constraints
      sparse_pauli_result = G_full.penalty*(sparse_pauli_H1  + sparse_pauli_H3i + sparse_pauli_H3ii + sparse_pauli_H3v + sparse_pauli_H3vi + sparse_pauli_H3vii)

    sparse_evo = PauliEvolutionGate(sparse_pauli_result.simplify(), time=gamma)
    qc.append(sparse_evo, range(qc.num_qubits))    
    return qc


def get_H1_vehicle_routing(qc, G_full, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for edge in G_full.edges:
      sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
      sparse_pauli_sum_j = get_sum_j(qc, G_full, edge)
      sparse_pauli_result_s_t = sparse_pauli_I - sparse_pauli_sum_j
      sparse_pauli_result = sparse_pauli_result + sparse_pauli_result_s_t.compose(sparse_pauli_result_s_t)

    return sparse_pauli_result.simplify()


def get_H3i_vehicle_routing(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    # only one agent
    origin = G.origin_destination_tuples[0][0]
    j = 0 
    # for each agent, fix its origin at time 0 from the summation
    sum_s_t_incoming = get_sum_s_t(qc,G,  j, fix_source=origin)
    sum_s_t_outgoing = get_sum_s_t(qc,G,  j, fix_terminal=origin)

    new_term = sum_s_t_incoming - sum_s_t_outgoing + sparse_pauli_I
    sparse_pauli_result = new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3viii_vehicle_routing(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    # only one agent, and origin == dest
    origin = G.origin_destination_tuples[0][0]
    j = 0 
    # for each agent, fix its origin at time 0 from the summation
    sum_s_t_incoming = get_sum_s_t(qc, G, j, fix_terminal=origin)

    new_term = sum_s_t_incoming - sparse_pauli_I
    sparse_pauli_result = new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3ix_vehicle_routing(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    # only one agent, and origin == dest
    origin = G.origin_destination_tuples[0][0]
    j = 0
    # for each agent, fix its origin at time 0 from the summation
    sum_s_t_incoming = get_sum_s_t(qc, G, j, fix_source=origin)

    new_term = sum_s_t_incoming - sparse_pauli_I
    sparse_pauli_result = new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3ii_vehicle_routing(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))

    # only one agent
    dest = G.origin_destination_tuples[0][1]
    j = 0 
    # for each agent, fix its origin at time 0 from the summation
    sum_s_t_incoming = get_sum_s_t(qc,G,  j, fix_source=dest)
    sum_s_t_outgoing = get_sum_s_t(qc,G,  j, fix_terminal=dest)

    new_term = sum_s_t_incoming - sum_s_t_outgoing - sparse_pauli_I
    sparse_pauli_result = sparse_pauli_result + new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3v_vehicle_routing(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    origin = G.origin_destination_tuples[0][0]
    destination = G.origin_destination_tuples[0][1]
    max_deg = G.max_deg
    j=0
    for v in G.nodes:
      exclusion_dict_origin = {'s':origin, 't':'None'}
      exclusion_dict_dest = {'s':destination, 't':'None'}
      sum_s_t_sparse_pauli = get_sum_s_t(qc, G, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source=v, fix_terminal='None')

      product = sparse_pauli_I
      for k in range(1, max_deg+1):
        new_factor_k=(sum_s_t_sparse_pauli - k*sparse_pauli_I)
        new_factor=new_factor_k.compose(new_factor_k.simplify())
        product = product.compose(new_factor)

      new_term = product.simplify()
      sparse_pauli_result = sparse_pauli_result + new_term

    return sparse_pauli_result.simplify()

def get_H3vi_vehicle_routing(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    origin = G.origin_destination_tuples[0][0]
    destination = G.origin_destination_tuples[0][1]
    max_deg = G.max_deg
    j=0
    for v in G.nodes:
      exclusion_dict_origin = {'s':'None', 't':origin}
      exclusion_dict_dest = {'s':'None', 't':destination}
      sum_s_t_sparse_pauli = get_sum_s_t(qc, G, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source='None', fix_terminal=v)
  

      product = sparse_pauli_I
      for k in range(1, max_deg+1):
        new_factor_k=(sum_s_t_sparse_pauli - k*sparse_pauli_I)
        new_factor=new_factor_k.compose(new_factor_k.simplify())
        product = product.compose(new_factor)

      new_term = product.simplify()
      sparse_pauli_result = sparse_pauli_result + new_term

    return sparse_pauli_result.simplify()

def get_H3vii_vehicle_routing(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    origin = G.origin_destination_tuples[0][0]
    destination = G.origin_destination_tuples[0][1]
    j=0
    for v in G.nodes:
        if origin==destination:
            exclusion_dict_origin = {'s':'None', 't':'None'}
            exclusion_dict_dest = {'s':'None', 't':'None'}
            sum_s_t_incoming_sparse_pauli = get_sum_s_t(qc, G, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source='None', fix_terminal=v)
            sum_s_t_outgoing_sparse_pauli = get_sum_s_t(qc, G, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source=v, fix_terminal='None')
    
        else:
            exclusion_dict_origin = {'s':'None', 't':origin}
            exclusion_dict_dest = {'s':'None', 't':destination}
            sum_s_t_incoming_sparse_pauli = get_sum_s_t(qc, G, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source='None', fix_terminal=v)
    
            exclusion_dict_origin = {'s':origin, 't':'None'}
            exclusion_dict_dest = {'s':destination, 't':'None'}
            sum_s_t_outgoing_sparse_pauli = get_sum_s_t(qc, G, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source=v, fix_terminal='None')
    
        sparse_pauli_result = sparse_pauli_result.simplify() + (sum_s_t_incoming_sparse_pauli - sum_s_t_outgoing_sparse_pauli).compose(sum_s_t_incoming_sparse_pauli - sum_s_t_outgoing_sparse_pauli)
    return sparse_pauli_result.simplify()

def get_sum_j(qc, G_full, edge):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    j = 0
    ix = get_ix(qc, G_full, j, edge)
    real_ix = total_num_qubits - ix - 1
    pauli_string = pauli_string_I[:real_ix]+'Z' + pauli_string_I[(real_ix + 1):]
    sparse_pauli_Z = SparsePauliOp([pauli_string], np.array([1]))

    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_Z = 0.5*(sparse_pauli_Z + sparse_pauli_I)
    sparse_pauli_result = sparse_pauli_result.simplify() + sparse_pauli_Z

    return sparse_pauli_result.simplify()
   
def get_sum_s_t(qc,  G, j, exclusion_dicts='None', fix_source='None', fix_terminal='None'):
    # exclude_o could be a tuple
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for tuple_ix, s_t in enumerate(G.edges):
      s = s_t[0]
      t = s_t[1]

      # check for fixing source and terminal:      
      if fix_source!='None':
        if s != fix_source:
          continue
        
      if fix_terminal!='None':
        if t != fix_terminal:
          continue

      # check for exclusions
      if exclusion_dicts!='None':
        continue_flag = check_exclusions(s, t, exclusion_dicts)
        if continue_flag:
          continue

      if s_t in G.edges: 
        ix = get_ix(qc, G, j, s_t)
      else:
        continue

      real_ix = total_num_qubits - ix - 1
      pauli_string = pauli_string_I[:real_ix]+'Z' + pauli_string_I[(real_ix + 1):]
      sparse_pauli_Z = SparsePauliOp([pauli_string], np.array([1]))

      sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
      sparse_pauli_Z = 0.5*(sparse_pauli_Z + sparse_pauli_I)
      sparse_pauli_result = sparse_pauli_result.simplify() + sparse_pauli_Z

    return sparse_pauli_result.simplify()


def get_ix(qc, G_full, j, edge):
    arc_ix = list(G_full.edges).index(edge)
    qubit_ix = len(G_full.edges)*j + arc_ix
    return qubit_ix


def get_qaoa_circuit(subgraph_agent_j, assigned_arcs, beta, gamma, initial_path=None):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    # create full graph from demand graph
    # create circuit using full graph
    qc = qc_full_graph(subgraph_agent_j)
    qc.barrier()
    #origin_eq_dest_flag=False
    #if initial_path[0][0]==initial_path[len(initial_path)-1][1]:
    #  origin_eq_dest_flag=True
    if subgraph_agent_j.warm_start and initial_path!=None:
      qc = qc_set_initial_states(qc, subgraph_agent_j, initial_path)
    else:
      qc.h(range(qc.num_qubits))
    # second, apply p alternating operators
    for i in range(p):
        qc = get_cost_operator_circuit(qc, subgraph_agent_j, gamma[i])
        qc = get_mixer_operator_circuit(qc, beta[i])
        
    # Finally, do not forget to measure the solution qubits!
    qc.barrier(range(qc.num_qubits))
    classical_bits = range(qc.num_classical)
    qubits = range(qc.num_qubits)
    for i,j in zip(qubits, classical_bits):
        qc.measure(i, j)
    return qc

def demand_graph_obj(qc, G, x):
  H1 = H1_obj(qc, G, x)
  origin_dest=G.origin_destination_tuples[0]
  origin=origin_dest[0]
  dest=origin_dest[1]
  if origin==dest:
    H3v = H3v_obj(qc, G, x)
    H3vi = H3vi_obj(qc, G, x)
    H3vii = H3vii_obj(qc, G, x)
    cost=0 
    return cost + G.penalty*(H1 + H3v + H3vi + H3vii)
  else:
    H3i = H3i_obj(qc, G, x)
    H3ii = H3ii_obj(qc, G, x)
    H3v = H3v_obj(qc, G, x)
    H3vi = H3vi_obj(qc, G, x)
    H3vii = H3vii_obj(qc, G, x)
    cost=0 
    return cost + G.penalty*(H1 + H3i + H3ii + H3v + H3vi + H3vii)

def is_feasible_demand_graph(qc, G, x):
  H1 = H1_obj(qc, G, x)
  origin_dest=G.origin_destination_tuples[0]
  origin=origin_dest[0]
  dest=origin_dest[1]
  if origin==dest:
    H3v = H3v_obj(qc, G, x)
    H3vi = H3vi_obj(qc, G, x)
    H3vii = H3vii_obj(qc, G, x)
    H3viii = H3viii_obj(qc, G, x)
    H3ix = H3ix_obj(qc, G, x)
    is_feasible= G.penalty*(H1 + H3v + H3vi + H3vii + H3viii + H3ix)
  else:
    H3i = H3i_obj(qc, G, x)
    H3ii = H3ii_obj(qc, G, x)
    H3v = H3v_obj(qc, G, x)
    H3vi = H3vi_obj(qc, G, x)
    H3vii = H3vii_obj(qc, G, x)
    is_feasible= G.penalty*(H1  + H3i + H3ii + H3v + H3vi + H3vii)
  if is_feasible==0:
    return True
  return False

def is_optimal_demand_graph_obj_wo_time_3_4_1(qc, G, x):
    optimal_solution_dict = get_optimal_solution_dicts_3_4()
    if x==list(optimal_solution_dict.keys())[0]:
      return True
    return False

def H1_obj(qc, G_full, x):
  # check all arcs in demand graph are traversed
  running_sum = 0
  for ix, edge in enumerate(G_full.edges):
    if G_full.edges[edge]['is_demand_arc']:
       new_term = (1 - int(x[ix]))**2
       running_sum = running_sum + new_term
  return running_sum

def H3i_obj(qc, G, x):
  # incoming - outgoing = -1 at origin
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  j = 0 # only one agent
  sum_outgoing = sum_s_t_obj(qc, G, x, j, fix_source=origin)
  sum_incoming = sum_s_t_obj(qc, G, x, j, fix_terminal=origin)
  running_sum = running_sum + (sum_incoming - sum_outgoing + 1)**2
  return running_sum

def H3viii_obj(qc, G, x):
  # if o==d, then number incoming = 1 at origin
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  j = 0 # only one agent
  sum_incoming = sum_s_t_obj(qc, G, x, j, fix_terminal=origin)
  running_sum = running_sum + (sum_incoming - 1)**2
  return running_sum

def H3ix_obj(qc, G, x):
  # if o==d, then number outgoing = 1 at origin
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  j = 0 # only one agent
  sum_outgoing = sum_s_t_obj(qc, G, x, j, fix_source=origin)
  running_sum = running_sum + (sum_outgoing - 1)**2
  return running_sum

def H3ii_obj(qc, G, x):
  # incoming - outgoing = 1 at dest
  running_sum = 0
  dest = G.origin_destination_tuples[0][1]
  j = 0 # only one agent
  sum_s_t_source = sum_s_t_obj(qc, G, x, j, fix_source=dest)
  sum_s_t_terminal = sum_s_t_obj(qc, G, x, j, fix_terminal=dest)
  running_sum = running_sum + (sum_s_t_terminal - sum_s_t_source - 1)**2
  return running_sum

def H3iii_obj(qc, G, x):
  # Exactly one incoming arc *to destination* at time n for each agent
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    destination = agent_o_d[1]
    sum_s_t = sum_s_t_obj(qc, x, j, fix_terminal=destination)
    running_sum = running_sum + (sum_s_t - 1)**2
  return running_sum

def H3iv_obj(qc, G, x):
  # No outgoing arcs from destination for each agent 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    destination = agent_o_d[1]
    sum_s_t = sum_s_t_obj(qc, x, j, fix_source=destination)
    running_sum = running_sum + sum_s_t 
  return running_sum

def H3v_obj(qc, G, x):
  # 1 or more  outgoing arcs for all vertices 
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  destination = G.origin_destination_tuples[0][1]
  max_deg = G.max_deg
  for v in G.nodes:
      j = 0
      sum_s_t = sum_s_t_obj(qc, G, x, j, fix_source=v, fix_terminal='None')
      product = 1
      for k in range(1, max_deg+1):
        product = product*(sum_s_t - k)**2
      running_sum = running_sum + product
  return running_sum

def H3vi_obj(qc, G, x):
  # at least 1 outgoing arc for all vertices except origin and destination 
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  destination = G.origin_destination_tuples[0][1]
  max_deg = G.max_deg
  for v in G.nodes:
      j = 0
      sum_s_t = sum_s_t_obj(qc, G, x, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source='None', fix_terminal=v)
      product = 1
      for k in range(1, max_deg+1):
        product = product*(sum_s_t - k)**2
      running_sum = running_sum + product
  return running_sum

def H3vii_obj(qc, G, x):
  # Number incoming arcs = Number outgoing arcs at next timestep for all vertices except origin and destination 
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  destination = G.origin_destination_tuples[0][1]
  j=0
  for v in G.nodes:
    if origin==destination:
      exclusion_dict_origin = {'s':'None', 't':'None'}
      exclusion_dict_dest = {'s':'None', 't':'None'}

      sum_s_t_incoming = sum_s_t_obj(qc, G, x, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source='None', fix_terminal=v)
      sum_s_t_outgoing = sum_s_t_obj(qc, G, x, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source=v, fix_terminal='None')

    else:
      exclusion_dict_origin = {'s':'None', 't':origin}
      exclusion_dict_dest = {'s':'None', 't':destination}

      sum_s_t_incoming = sum_s_t_obj(qc, G, x, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source='None', fix_terminal=v)
    
      exclusion_dict_origin = {'s':origin, 't':'None'}
      exclusion_dict_dest = {'s':destination, 't':'None'}

      sum_s_t_outgoing = sum_s_t_obj(qc, G, x, j, exclusion_dicts=[exclusion_dict_origin, exclusion_dict_dest], fix_source=v, fix_terminal='None')

    running_sum = running_sum + (sum_s_t_incoming - sum_s_t_outgoing)**2
  return running_sum

def sum_s_t_obj(qc, G, x, j, exclusion_dicts='None', fix_source='None', fix_terminal='None'):
    running_sum_s_t = 0
    edges = G.edges
    for tuple_ix, edge in enumerate(edges):
      s_t = edge
      s = s_t[0]
      t = s_t[1]

      # check for fixing source and terminal:      
      if fix_source!='None':
        if s != fix_source:
          continue
        
      if fix_terminal!='None':
        if t != fix_terminal:
          continue

      # check for exclusions
      if exclusion_dicts!='None':
        continue_flag = check_exclusions(s, t, exclusion_dicts)
        if continue_flag:
          continue

      if (s,t) in G.edges: 
        ix = get_ix(qc, G, j, edge)
      else:
        continue

      running_sum_s_t = running_sum_s_t + int(x[ix]) 
    return running_sum_s_t

def check_exclusions(s, t, exclusion_dicts):
  continue_flag=False
  for exclusion_dict in exclusion_dicts:
    exclude_s = exclusion_dict['s']    
    exclude_t = exclusion_dict['t']    
    if exclude_s!='None': 
      if s==exclude_s:
        continue_flag=True
        return continue_flag

    if exclude_t!='None': 
      if t==exclude_t:
        continue_flag=True
        return continue_flag
  return continue_flag

def sum_j_obj(qc, G_full, x, edge):
    running_sum_j = 0
    for j in range(G_full.m):
        ix = get_ix(qc, G_full, j, edge)
        running_sum_j = running_sum_j + int(x[ix])
    return running_sum_j

def compute_energy(qc, G, counts):
    energy = 0
    total_counts = 0
    for meas, meas_count in counts.items():
        obj_for_meas = demand_graph_obj(qc, G, meas)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts

def invert_counts(counts):
    return {k[::-1]:v for k, v in counts.items()}

def get_black_box_objective(G, assigned_arcs, p, initial_path=None):
    backend = Aer.get_backend('aer_simulator_matrix_product_state')
    #backend.set_options(method='stabilizer')
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(G, assigned_arcs, beta, gamma, initial_path)
        counts = execute(qc, backend).result().get_counts()
        # return the energy.  notice we need to invert the counts before passing them to compute_energy
        return compute_energy(qc, G, invert_counts(counts))
    return f


def get_histogram(qc, G, counts, p, objective_function): 
    energies = defaultdict(int)
    for k, v in counts.items():
        energies[objective_function(qc, G, k)] += v
           
    obj_fn_values, counts = zip(*energies.items())
    return obj_fn_values, counts


def run_qaoa_agent_j(subgraph_agent_j, assigned_arcs, p, initial_path=None, maxiter=None,betas_gammas_init=None):
    # p is the number of QAOA alternating operators
    obj = get_black_box_objective(subgraph_agent_j, assigned_arcs, p, initial_path)
    if betas_gammas_init:
      betas_gammas_p = betas_gammas_init
    else:
      betas_gammas_p = matlib.repmat([0.81069872, 2.2067517], 1, p)
    if maxiter==None:
      maxiter=60*p
    res_sample = minimize(obj, betas_gammas_p, method='Nelder-Mead', options={'maxiter':maxiter, 'disp': True})
    return res_sample

def state_num2str(basis_state_as_num, nqubits):
    return '{0:b}'.format(basis_state_as_num).zfill(nqubits)

def state_str2num(basis_state_as_str):
    return int(basis_state_as_str, 2)

def state_reverse(basis_state_as_num, nqubits):
    basis_state_as_str = state_num2str(basis_state_as_num, nqubits)
    new_str = basis_state_as_str[::-1]
    return state_str2num(new_str)

def get_adjusted_state(state):
    nqubits = np.log2(state.shape[0])
    if nqubits % 1:
        raise ValueError("Input vector is not a valid statevector for qubits.")
    nqubits = int(nqubits)

    adjusted_state = np.zeros(2**nqubits, dtype=complex)
    for basis_state in range(2**nqubits):
         adjusted_state[state_reverse(basis_state, nqubits)] = state[basis_state]
    return adjusted_state

def compute_inner_product(state_vec, optimal_solution_dict):
    # find common bitstrings in the two dictionaries
    # multiply the amplitudes
    # sum them
    result = 0
    for item in state_vec.items():
        key=item[0]
        if key in optimal_solution_dict.keys():
            amp1=state_vec[key]
            amp2=optimal_solution_dict[key]
            result += amp1*amp2
    return np.abs(result)

def success_probability(state_vec, optimal_solution_dicts):
    success_prob = 0
    for dict_i in optimal_solution_dicts:
      inner_product = compute_inner_product(state_vec, dict_i)
      success_prob += inner_product**2
    return success_prob

def get_success_prob(G, res_sample, optimal_solution_dicts, p):
    optimal_theta=res_sample['x']
    backend = Aer.get_backend('statevector_simulator')
    qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:])
    sv = get_adjusted_state(execute(qc, backend).result().get_statevector())
    state_vec = state_to_ampl_counts(sv)
    success_prob = success_probability(state_vec, optimal_solution_dicts)
    return success_prob

def get_optimal_solution_dicts_3_4():
    # enumerate all possible optimal bitstrings 
    optimal_solution_dict={'1010':1}
    return optimal_solution_dict


def get_paths(G):
    paths=[]
    for agent_o_d in G.origin_destination_tuples:
        origin = agent_o_d[0]
        dest = agent_o_d[1]
        path = nx.dijkstra_path(G, origin, dest)
        paths.append(path)
    return paths

def qc_set_initial_states(qc, G_full, initial_path):
    for i,arc in enumerate(initial_path):
      j = 0
      ix=get_ix(qc, G_full, j, arc)
      qc.x(ix)
    return qc

def state_to_ampl_counts(vec, eps=1e-15):
    """Converts a statevector to a dictionary
    of bitstrings and corresponding amplitudes
    """
    qubit_dims = np.log2(vec.shape[0])
    if qubit_dims % 1:
        raise ValueError("Input vector is not a valid statevector for qubits.")
    qubit_dims = int(qubit_dims)
    counts = {}
    str_format = '0{}b'.format(qubit_dims)
    for kk in range(vec.shape[0]):
        val = vec[kk]
        if val.real**2+val.imag**2 > eps:
            counts[format(kk, str_format)] = val
    return counts

def get_grid(p):
  nx, ny = (50, 50)
  gammas = np.linspace(0, np.pi, nx)
  betas = np.linspace(0, np.pi, ny)
  xv, yv = np.meshgrid(gammas, betas)

def get_arc_dict_(G_full, agent_arcs):
    arc_dict = {}
    for arc in G_full.edges:
        if arc in agent_arcs:
            arc_dict[arc] = 1       
        else:
            arc_dict[arc] = 0
    return arc_dict

# Create full graph
def get_full_graph(G_demand):
    # get new directed graph
    G_full = nx.DiGraph()
    G_full = nx.complete_graph(len(G_demand.nodes), nx.DiGraph())
    G_full.m = G_demand.m 
    G_full.warm_start = G_demand.warm_start
    G_full.penalty = G_demand.penalty
    # add attributes marking arcs that are demand arcs
    arc_dict = get_arc_dict_(G_full, G_demand)
    nx.set_edge_attributes(G_full, arc_dict, name='is_demand_arc')
    return G_full 
   
def get_initial_paths(G_full, G_demand):
    # divide the arcs of the demand graph into "m" pieces
    list_of_arcs = list(G_demand.edges)
    initial_paths = []
    agent_arcs = []
    for agent_j_arcs in split(list_of_arcs, G_full.m):
        initial_path = get_initial_path(agent_j_arcs)
        initial_paths.append(initial_path)
        agent_arcs.append(agent_j_arcs)
    return agent_arcs, initial_paths

def assign_arcs(G_demand):
    # divide the arcs of the demand graph into "m" pieces
    list_of_arcs = list(G_demand.edges)   
    agent_arcs = []
    for agent_j_arcs in split(list_of_arcs, G_demand.m):
        agent_arcs.append(agent_j_arcs)
    return agent_arcs 

def get_start_arc(assigned_arcs):
    terminal_vertices = [arc[1] for arc in assigned_arcs]
    for arc in assigned_arcs:
      if arc[0] in terminal_vertices:
        continue
      else:
        return arc
    return []


def get_initial_path(assigned_arcs):
    # start at arbitrary demand arc
    edge_list = assigned_arcs
    path = []
    eulerian_path = is_eulerian_path(assigned_arcs)
    if eulerian_path!=[]:
      # assigned arcs form a Directed Set Cover. Done
      return eulerian_path
    for ix, edge in enumerate(edge_list):
        if ix == 0:
            start_arc = edge
            path.append(start_arc)
        else:
            # check if there exists an outgoing arc that isn't already in the path
            # if so --> take it
            # else, add a connecting arc to the path, to connect to next assigned arc
            # check if arcs are already connected, and if so, add next arc if not in the path
            prev_edge = edge_list[ix-1]
            if edge[0] == prev_edge[1]:
                path.append(edge)
            # if not connected, then connect them via connecting arc
            else:
                new_arc = connect_arcs(prev_edge, edge)
                # append both new_arc, and edge
                path.append(new_arc)
                path.append(edge)
    return path

def is_eulerian_path(assigned_arcs):
    # create graph from assigned arcs, and see if eulerian path exists
    G_assigned_arcs = nx.DiGraph()    
    G_assigned_arcs.add_edges_from(assigned_arcs)    
    
    if nx.has_eulerian_path(G_assigned_arcs):
        eulerian_path = nx.eulerian_path(G_assigned_arcs, source=None, keys=False)
    else:
        eulerian_path = []
    return eulerian_path


def connect_arcs(arc1, arc2):
    # given arc1, arc2 from demand graph, connect terminal of arc1 to source of arc2
    return arc1[1], arc2[0]

def chunks(list_of_arcs, n):
    """Yield successive n-sized chunks from lst."""
    for i in range(0, len(list_of_arcs), n):
        yield list_of_arcs[i:i + n]

def split(a, n):
    k, m = divmod(len(a), n)
    return (a[i*k+min(i, m):(i+1)*k+min(i+1, m)] for i in range(n))

def get_demand_arcs(G_full, G_demand):
    demand_arcs=[1 if edge in list(G_demand.edges) else 0 for edge in list(G_full.edges)]
    return demand_arcs

def get_subgraph_agent_j(agent_arcs, warm_start, penalty):
    agent_nodes = []
    for arc in agent_arcs:
        agent_nodes.append(arc[0])
        agent_nodes.append(arc[1])
    agent_nodes = list(set(agent_nodes))
    # get new directed subgraph for agent j
    G_subgraph = nx.DiGraph()
    G_subgraph.add_nodes_from(agent_nodes)
    G_subgraph.add_edges_from(itertools.permutations(agent_nodes, 2))

    # add attributes marking arcs that are demand arcs
    arc_dict = get_arc_dict_(G_subgraph, agent_arcs)
    nx.set_edge_attributes(G_subgraph, arc_dict, name='is_demand_arc')
    G_subgraph.warm_start = warm_start
    G_subgraph.penalty = penalty
    G_subgraph.max_deg=max([elm[1] for elm in list(G_subgraph.degree())])
    return G_subgraph


if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 QAOA_MAEP_0_demand_graph.py  --graph 3_4_1 --arc_indices 0 2 9  --warm_start --penalty 10 --p 1'
    parser = argparse.ArgumentParser(description='run maep vehicle routing.')
    parser.add_argument('--graph', type=str, default='', help='which graph? ')
    parser.add_argument('--arc_indices', nargs='+', default='', help=' which arc indices are assigned to this agent? ')
    parser.add_argument('--warm_start', action=argparse.BooleanOptionalAction)
    parser.add_argument('--penalty', type=int, default=1, help='penalty ')
    parser.add_argument('--p', type=int, default=1, help=' circuit depth ')
    parser.add_argument('--agent_ix', type=int, default=1, help=' agent index ')
    
    args = parser.parse_args()
    warm_start = args.warm_start
    penalty = args.penalty
    graph = args.graph
    p = args.p
    agent_ix = args.agent_ix
    arc_indices = args.arc_indices

    # get the **full graph** which is the scenario we're running this for
    if graph=='3_4_1':
      G = G_3_4_1
    if graph=='4_6_1':
      G = G_4_6_1
    if graph=='4_6_2':
      G = G_4_6_2
 
    # Four major parts to this:
    # 1) using arc indices, create subgraph for agent j
    # 2) set origin and destination for agent j 
    # 3) run qaoa for agent j
    # save the res sample
    assigned_arcs = [list(G.edges)[int(ix)] for ix in arc_indices]
    # create subgraph, and inherit the properties of the graph G
    subgraph_agent_j = get_subgraph_agent_j(assigned_arcs, warm_start, penalty)

    if not subgraph_agent_j.warm_start:
      initial_path = None
      origin=list(subgraph_agent_j.nodes)[0]
      dest=list(subgraph_agent_j.nodes)[1]
    else:
      initial_path = get_initial_path(assigned_arcs)
      if set(initial_path)==set(assigned_arcs):
        all_arcs_flag=True  
      
      origin = initial_path[0][0]
      dest = initial_path[-1][1]

    origin_dest_tuple = [(origin, dest)]
    subgraph_agent_j.origin_destination_tuples=origin_dest_tuple

    maxiter=70*p

    network_name=str(len(G.nodes))+'_'+str(len(G.edges))+'_'+str(G.m)
    directory = 'demand_graph_'+network_name+'/'

    # pickle the arc assignment
    with open(directory+'maep_0_demand_graph_assigned_arcs_p='+str(p)+'_'+network_name+'_warm_start='+str(subgraph_agent_j.warm_start)+'_penalty='+str(subgraph_agent_j.penalty)+'_agent_ix='+str(agent_ix)+'.pickle', 'wb') as file_:
      cloudpickle.dump(assigned_arcs, file_)

    # pickle the initial_path
    with open(directory+'maep_0_demand_graph_initial_path_p='+str(p)+'_'+network_name+'_warm_start='+str(subgraph_agent_j.warm_start)+'_penalty='+str(subgraph_agent_j.penalty)+'_agent_ix='+str(agent_ix)+'.pickle', 'wb') as file_:
      cloudpickle.dump(initial_path, file_)

    if all_arcs_flag:
      res_sample = 0
    else:
      res_sample = run_qaoa_agent_j(subgraph_agent_j, assigned_arcs, p, initial_path, maxiter=maxiter, betas_gammas_init=None)

    ##### Create directory if doesn't exist
    if not os.path.isdir(directory):
        os.mkdir(directory)

    file_name = directory+'maep_0_demand_graph_res_sample_p='+str(p)+'_'+network_name+'_agent_ix='+str(agent_ix)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'.pickle'

    with open(file_name, 'wb') as file_:
        cloudpickle.dump(res_sample, file_)
 
