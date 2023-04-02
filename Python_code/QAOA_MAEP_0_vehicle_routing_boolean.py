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


# In[52]:

from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter

# ### Set up circuit


def qc_circuit_vehicle_routing(G):
    # Input qubits
    num_vertices = len(G.nodes)
    # number of timesteps corresponds to number vertices visited
    # TODO:  set = number of edges, for now, just 2 arcs
    num_arcs = len(G.edges)
    num_timesteps = num_arcs
    num_agents = G.m

    num_qubits = (num_arcs*num_agents)
    num_classical = num_qubits
    qc = QuantumCircuit(num_qubits, num_classical)

    qc.num_agents = num_agents
    qc.num_timesteps = num_timesteps
    qc.num_arcs = num_arcs
    qc.num_classical = num_classical
    qc.num_vertices = num_vertices

    adjacency = nx.adjacency_matrix(G).todense()
    if G.warm_start:
      G.paths = get_paths(G)
      qc = qc_get_initial_state(qc,G)
    return qc


def generate_s_t_tuples(adjacency):
    s_t_tuples = []
    num_rows_num_cols = np.shape(adjacency)
    num_rows = num_rows_num_cols[0]
    num_cols = num_rows_num_cols[1]
    for s in range(num_rows):
        for t in range(num_cols):
            if adjacency[s,t]:
                s_t_tuples.append((s,t))
    return s_t_tuples


def get_s_t_ix(s_t_tuples, s, t):
    for ix,s_t in enumerate(s_t_tuples):
      if all([s_t[0] == s,  s_t[1] == t]):
        return ix
    print('invalid s,t index: s='+str(s)+', t=' + str(t))
         
def append_x_term(qc, q1, beta):
    qc.rx(beta, q1)
    return qc


def get_mixer_operator_circuit(qc, beta):
    # apply mixer only to solution qubits and ancilla qubits
    for n in range(qc.num_qubits):
        qc = append_x_term(qc, n, beta)
    return qc


def get_cost_operator_circuit(qc, G, gamma):
    sparse_pauli_H1 = get_H1_vehicle_routing(qc, G)
#    sparse_pauli_H2 = get_H2_vehicle_routing(qc, G)
#    sparse_pauli_H3i = get_H3i_vehicle_routing(qc, G)
#    sparse_pauli_H3ii = get_H3ii_vehicle_routing(qc, G)
#    sparse_pauli_H3iii = get_H3iii_vehicle_routing(qc, G)
#    sparse_pauli_H3iv = get_H3iv_vehicle_routing(qc, G)
#    sparse_pauli_H3v = get_H3v_vehicle_routing(qc, G)
#    sparse_pauli_H3vi = get_H3vi_vehicle_routing(qc, G)
#    sparse_pauli_H3vii = get_H3vii_vehicle_routing(qc, G)

    # AND between all:
    pauli_string_I = 'I'*qc.num_qubits
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_paulis = [sparse_pauli_H1]#, sparse_pauli_H2, sparse_pauli_H3i, sparse_pauli_H3ii, sparse_pauli_H3iii, sparse_pauli_H3iv, sparse_pauli_H3v, sparse_pauli_H3vi, sparse_pauli_H3vii]
    #sparse_paulis = [sparse_pauli_H1, sparse_pauli_H2, sparse_pauli_H3i, sparse_pauli_H3ii, sparse_pauli_H3iii, sparse_pauli_H3iv, sparse_pauli_H3v, sparse_pauli_H3vi, sparse_pauli_H3vii]
    for sp in sparse_paulis:
      sparse_pauli_result = sparse_pauli_result.compose(sp)

    sparse_evo = PauliEvolutionGate(sparse_pauli_result.simplify(), time=gamma)
    qc.append(sparse_evo, range(qc.num_qubits))    
    return qc


def get_H1_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_paulis=[] 

    for v in G.nodes:
      outgoing_flag = True
      # for each vertex, treat it as an origin and check that exactly one outgoing arc 
      sparse_pauli_result_arc = get_XOR_between_arcs(qc, G, v, outgoing_flag)
      sparse_paulis = sparse_paulis.append(sparse_pauli_result_arc)

    sparse_pauli = get_XOR_btwn_sparse_paulis(qc, sparse_paulis)
    return sparse_pauli

def get_XOR_btwn_sparse_paulis(qc, sparse_paulis):
    # generate Hamiltonian for the OR between functions represented by the sparse Paulis in the list
    terms = []
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for pauli in sparse_paulis:
        sparse_pauli_result = sparse_pauli_result.compose(pauli)
    sparse_pauli_result = 0.5*(sparse_pauli_I - sparse_pauli_result)
    return sparse_pauli_result.simplify()

def get_XOR_between_arcs(qc, G, v, outgoing_flag=True):
    total_num_qubits = qc.num_qubits
    # compute XOR between all incoming/outgoing arcs from vertex ="v"
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    if outgoing_flag:
      s_t_index=0 # get all arcs with source = v
    else:
      s_t_index=1 # get all arcs with terminal = v
    arcs_w_indices = [(ix, arc) for (ix, arc) in enumerate(G.edges)]
    filtered_arcs = [arc for arc in arcs_w_indices if arc[1][s_t_index]==v]
    filtered_arc_indices= [arc_ix[0] for arc_ix in filtered_arcs]
    
    pauli_string = pauli_string_I
    # get XOR between all arc indices
    for ix in filtered_arc_indices:
        real_ix = total_num_qubits - ix - 1
        pauli_string = pauli_string[:real_ix]+'Z' + pauli_string[(real_ix + 1):]
    
    sparse_pauli_Z = SparsePauliOp([pauli_string], np.array([1]))
    sparse_pauli_result = 0.5*(sparse_pauli_I - sparse_pauli_Z)
    return sparse_pauli_result.simplify()

#def get_XOR_between_origins(qc, G, outgoing_flag=True):


def get_H2_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for i in range(qc.num_timesteps):
      for j in range(qc.num_agents):
        sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
        sparse_pauli_sum_s_t = get_sum_s_t(qc, i, j, exclusion_dicts='None', fix_source='None', fix_terminal='None') 

        sparse_pauli_result_s_t = sparse_pauli_sum_s_t - sparse_pauli_I 
        sparse_pauli_result =  sparse_pauli_result.simplify() + sparse_pauli_result_s_t.compose(sparse_pauli_sum_s_t)

    return sparse_pauli_result.simplify()

def get_H3i_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for j, agent_o_d in enumerate(qc.origin_destination_tuples):
      # for each agent, ensure that exactly 1 outgoing arc from its origin is selected
      origin = agent_o_d[0]

      # for each agent, fix its origin at time 0 from the summation
      i = 0
      sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, fix_source=origin)

      new_term = sum_s_t_sparse_pauli - sparse_pauli_I
      sparse_pauli_result = sparse_pauli_result + new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3ii_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for j, agent_o_d in enumerate(qc.origin_destination_tuples):
      # for each agent, ensure that there are no incoming arcs to origin
      origin = agent_o_d[0]

      # for each agent, sum terminal=origin at time 0
      i = 0
      sum_s_t = get_sum_s_t(qc, i, j, fix_terminal=origin)

      new_term = sum_s_t.simplify()
      sparse_pauli_result = sparse_pauli_result + new_term

    return sparse_pauli_result.simplify()

def get_H3iii_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for j, agent_o_d in enumerate(qc.origin_destination_tuples):
      # Exactly one incoming arc *to destination* at time n for each agent 
      destination = agent_o_d[1]

      # for each agent, fix its origin at time 0 from the summation
      i = qc.num_timesteps-1
      sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, fix_terminal=destination)

      new_term = sum_s_t_sparse_pauli - sparse_pauli_I
      sparse_pauli_result = sparse_pauli_result + new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3iv_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for j, agent_o_d in enumerate(qc.origin_destination_tuples):
      origin = agent_o_d[0]
      destination = agent_o_d[1]
      for i in range(qc.num_timesteps):
        for v in G.nodes:

          # for each agent, sum terminal=origin at time 0
          i = qc.num_timesteps-1
          sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, fix_source=destination)
    
          new_term = sum_s_t_sparse_pauli.simplify()
          sparse_pauli_result = sparse_pauli_result + new_term

    return sparse_pauli_result.simplify()

def get_H3v_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for j, agent_o_d in enumerate(qc.origin_destination_tuples):
      origin = agent_o_d[0]
      destination = agent_o_d[1]
      for i in range(qc.num_timesteps):
        for v in G.nodes:
          if i==0:
            exclusion_dict_origin = {'i':0, 's':origin, 't':'None'}
            sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts=[exclusion_dict_origin], fix_source=v, fix_terminal='None')
  
          elif i==qc.num_timesteps - 1:
            exclusion_dict_dest = {'i':i, 's':destination, 't':'None'}
            sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts=[exclusion_dict_dest], fix_source=v, fix_terminal='None')
          else:
            sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts='None', fix_source=v, fix_terminal='None')

          new_term = (sum_s_t_sparse_pauli.simplify() - sparse_pauli_I).compose(sum_s_t_sparse_pauli)
          sparse_pauli_result = sparse_pauli_result + new_term

    return sparse_pauli_result.simplify()

def get_H3vi_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for j, agent_o_d in enumerate(qc.origin_destination_tuples):
      origin = agent_o_d[0]
      destination = agent_o_d[1]
      for i in range(qc.num_timesteps):
        for v in G.nodes:
          if i==0:
            exclusion_dict_origin = {'i':0, 's':'None', 't':origin}
            sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts=[exclusion_dict_origin], fix_source='None', fix_terminal=v)
  
          elif i==qc.num_timesteps - 1:
            exclusion_dict_dest = {'i':i, 's':'None', 't':destination}
            sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts=[exclusion_dict_dest], fix_source='None', fix_terminal=v)
          else:
            sum_s_t_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts='None', fix_source='None', fix_terminal=v)

          new_term = (sum_s_t_sparse_pauli.simplify() - sparse_pauli_I).compose(sum_s_t_sparse_pauli)
          sparse_pauli_result = sparse_pauli_result + new_term

    return sparse_pauli_result.simplify()

def get_H3vii_vehicle_routing(qc, G):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for j, agent_o_d in enumerate(qc.origin_destination_tuples):
      origin = agent_o_d[0]
      destination = agent_o_d[1]
      for i in range(qc.num_timesteps-1):
        for v in G.nodes:
          if i==0:
            exclusion_dict_origin = {'i':0, 's':'None', 't':origin}
            sum_s_t_curr_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts=[exclusion_dict_origin], fix_source='None', fix_terminal=v)
            exclusion_dict_origin = {'i':i+1, 's':origin, 't':'None'}
            sum_s_t_next_sparse_pauli = get_sum_s_t(qc, i+1, j, exclusion_dicts=[exclusion_dict_origin], fix_source=v, fix_terminal='None')
          # This is "i==qc.num_timesteps - 2" because we have "i+1" in the sum_s_t_next
          elif i==qc.num_timesteps - 2:
            exclusion_dict_dest = {'i':i, 's':destination, 't':'None'}
            sum_s_t_curr_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts=[exclusion_dict_dest], fix_source='None', fix_terminal=v)
            exclusion_dict_dest = {'i':i+1, 's':'None', 't':destination}
            sum_s_t_curr_sparse_pauli = get_sum_s_t(qc, i+1, j, exclusion_dicts=[exclusion_dict_dest], fix_source=v, fix_terminal='None')
          else:
            sum_s_t_curr_sparse_pauli = get_sum_s_t(qc, i, j, exclusion_dicts='None', fix_source='None', fix_terminal=v)
            sum_s_t_next_sparse_pauli = get_sum_s_t(qc, i+1, j, exclusion_dicts='None', fix_source=v, fix_terminal='None')
  
          sparse_pauli_result = sparse_pauli_result.simplify() + (sum_s_t_curr_sparse_pauli - sum_s_t_next_sparse_pauli).compose(sum_s_t_curr_sparse_pauli - sum_s_t_next_sparse_pauli)

    return sparse_pauli_result.simplify()

def get_sum_i_j(qc, s, t):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for i in range(qc.num_timesteps):
      for j in range(qc.num_agents):
        ix = get_ix(qc, i,j,s,t)
        real_ix = total_num_qubits - ix - 1
        pauli_string = pauli_string_I[:real_ix]+'Z' + pauli_string_I[(real_ix + 1):]
        sparse_pauli_Z = SparsePauliOp([pauli_string], np.array([1]))

        sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
        sparse_pauli_Z = 0.5*(sparse_pauli_Z + sparse_pauli_I)
        sparse_pauli_result = sparse_pauli_result.simplify() + sparse_pauli_Z

    return sparse_pauli_result.simplify()
   
def get_sum_s_t(qc, i, j, exclusion_dicts='None', fix_source='None', fix_terminal='None'):
    # exclude_o could be a tuple
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for tuple_ix, s_t in enumerate(qc.s_t_tuples):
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
        continue_flag = check_exclusions(i, s, t, exclusion_dicts)
        if continue_flag:
          continue

      if (s,t) in qc.s_t_tuples: 
        ix = get_ix(qc, i, j, s, t)
      else:
        continue

      real_ix = total_num_qubits - ix - 1
      pauli_string = pauli_string_I[:real_ix]+'Z' + pauli_string_I[(real_ix + 1):]
      sparse_pauli_Z = SparsePauliOp([pauli_string], np.array([1]))

      sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
      sparse_pauli_Z = 0.5*(sparse_pauli_Z + sparse_pauli_I)
      sparse_pauli_result = sparse_pauli_result.simplify() + sparse_pauli_Z

    return sparse_pauli_result.simplify()


def get_ix(qc, i, j, s, t): 
    arc_ix = get_s_t_ix(qc.s_t_tuples, s, t)
    qubit_ix = qc.num_agents*qc.num_arcs*i + qc.num_arcs*j + arc_ix
    return qubit_ix


def get_qaoa_circuit(G, beta, gamma):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    qc = qc_circuit_vehicle_routing(G)
    qc.barrier()
    # second, apply p alternating operators
    for i in range(p):
        qc = get_cost_operator_circuit(qc, G, gamma[i])
        qc = get_mixer_operator_circuit(qc, beta[i])
        
    # Finally, do not forget to measure the solution qubits!
    qc.barrier(range(qc.num_qubits))
    classical_bits = range(qc.num_classical)
    qubits = range(qc.num_qubits)
    for i,j in zip(qubits, classical_bits):
        qc.measure(i, j)
    return qc


def boolean_obj_vehicle_routing(qc, G, x):
  H1 = H1_obj(qc, G, x)
#  H2 = H2_obj(qc, G, x)
#  H3i = H3i_obj(qc, G, x)
#  H3ii = H3ii_obj(qc, G, x)
#  H3iii = H3iii_obj(qc, G, x)
#  H3iv = H3iv_obj(qc, G, x)
#  H3v = H3v_obj(qc, G, x)
#  H3vi = H3vi_obj(qc, G, x)
#  H3vii = H3vii_obj(qc, G, x)
  return H1 # + H2 + H3i + H3ii + H3iii + H3iv + H3v + H3vi + H3vii

def is_feasible_boolean_obj_vehicle_routing(qc, G, x):
  H2 = H2_obj(qc, G, x)
  H3i = H3i_obj(qc, G, x)
  H3ii = H3ii_obj(qc, G, x)
  H3iii = H3iii_obj(qc, G, x)
  H3iv = H3iv_obj(qc, G, x)
  H3v = H3v_obj(qc, G, x)
  H3vi = H3vi_obj(qc, G, x)
  H3vii = H3vii_obj(qc, G, x)
  is_feasible = H2 + H3i + H3ii + H3iii + H3iv + H3v + H3vi + H3vii
  if is_feasible==0:
    return True
  return False

def is_optimal_boolean_obj_vehicle_routing(qc, G, x):
  H1 = H1_obj(qc, G, x)
  if H1==0:
    return True
  return False


def H1_obj(qc, G, x):
  v=0
  s_t_index=0 # get all arcs with source = v
  arcs_w_indices = [(ix, arc) for (ix, arc) in enumerate(G.edges)]
  
  filtered_arcs = [arc for arc in arcs_w_indices if arc[1][s_t_index]==v]
  filtered_arc_indices= [arc_ix[0] for arc_ix in filtered_arcs]
  running_sum = 0
  for ix in filtered_arc_indices:
    new_term = int(x[ix])
    running_sum = running_sum + new_term
  if running_sum == 1:
    return 0 
  else:
    return 1

def H2_obj(qc, G, x):   
  # check one arc per timestep, per agent 
  running_sum = 0
  for i in range(qc.num_timesteps):
    for j in range(qc.num_agents):
      sum_s_t = sum_s_t_obj(qc, x, i, j) 
      new_term = (sum_s_t - 1)*sum_s_t
      running_sum = running_sum + new_term
  return running_sum

def H3i_obj(qc, G, x):   
  # Exactly one outgoing arc *from its origin* at time 0 for each agent 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    origin = agent_o_d[0]
    i = 0
    sum_s_t = sum_s_t_obj(qc, x, i, j, fix_source=origin)
    running_sum = running_sum + (sum_s_t - 1)**2
  return running_sum

def H3ii_obj(qc, G, x):   
  # No incoming arcs to origin at time 0 for each agent 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    origin = agent_o_d[0]
    i = 0
    sum_s_t = sum_s_t_obj(qc, x, i, j, fix_terminal=origin)
    running_sum = running_sum + sum_s_t 
  return running_sum

def H3iii_obj(qc, G, x):   
  # Exactly one incoming arc *to destination* at time n for each agent 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    destination = agent_o_d[1]
    i = qc.num_timesteps-1
    sum_s_t = sum_s_t_obj(qc, x, i, j, fix_terminal=destination)
    running_sum = running_sum + (sum_s_t - 1)**2
  return running_sum

def H3iv_obj(qc, G, x):
  # No outgoing arcs from destination at time n-1 for each agent 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    destination = agent_o_d[1]
    i = qc.num_timesteps - 1
    sum_s_t = sum_s_t_obj(qc, x, i, j, fix_source=destination)
    running_sum = running_sum + sum_s_t 
  return running_sum

def H3v_obj(qc, G, x):
  # 0 or 1 outgoing arcs for all vertices except origin and destination 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    origin = agent_o_d[0]
    destination = agent_o_d[1]
    for i in range(qc.num_timesteps):
      for v in G.nodes:
        if i==0:
          exclusion_dict_origin = {'i':0, 's':origin, 't':'None'}
          sum_s_t = sum_s_t_obj(qc, x, i, j, exclusion_dicts=[exclusion_dict_origin], fix_source=v, fix_terminal='None')

        elif i==qc.num_timesteps - 1:
          exclusion_dict_dest = {'i':i, 's':destination, 't':'None'}
          sum_s_t = sum_s_t_obj(qc, x, i, j, exclusion_dicts=[exclusion_dict_dest], fix_source=v, fix_terminal='None')
        else:
          sum_s_t = sum_s_t_obj(qc, x, i, j, exclusion_dicts='None', fix_source=v, fix_terminal='None')

        running_sum = running_sum + (sum_s_t - 1)*sum_s_t
  return running_sum

def H3vi_obj(qc, G, x):
  # 0 or 1 incoming arcs for all vertices except origin and destination 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    origin = agent_o_d[0]
    destination = agent_o_d[1]
    for i in range(qc.num_timesteps):
      for v in G.nodes:
        if i==0:
          exclusion_dict_origin = {'i':0, 's':origin, 't':'None'}
          sum_s_t = sum_s_t_obj(qc, x, i, j, exclusion_dicts=[exclusion_dict_origin], fix_source='None', fix_terminal=v)

        elif i==qc.num_timesteps - 1:
          exclusion_dict_dest = {'i':i, 's':destination, 't':'None'}
          sum_s_t = sum_s_t_obj(qc, x, i, j, exclusion_dicts=[exclusion_dict_dest], fix_source='None', fix_terminal=v)
        else:
          sum_s_t = sum_s_t_obj(qc, x, i, j, exclusion_dicts='None', fix_source='None', fix_terminal=v)

        running_sum = running_sum + (sum_s_t - 1)*sum_s_t
  return running_sum

def H3vii_obj(qc, G, x):
  # Number incoming arcs = Number outgoing arcs at next timestep for all vertices except origin and destination 
  running_sum = 0
  for j, agent_o_d in enumerate(qc.origin_destination_tuples):
    origin = agent_o_d[0]
    destination = agent_o_d[1]
    for i in range(qc.num_timesteps-1):
      for v in G.nodes:
        if i==0:
          exclusion_dict_origin = {'i':0, 's':'None', 't':origin}
          sum_s_t_curr = sum_s_t_obj(qc, x, i, j, exclusion_dicts=[exclusion_dict_origin], fix_source='None', fix_terminal=v)
          exclusion_dict_origin = {'i':i+1, 's':origin, 't':'None'}
          sum_s_t_next = sum_s_t_obj(qc, x, i+1, j, exclusion_dicts=[exclusion_dict_origin], fix_source=v, fix_terminal='None')
        # This is "i==qc.num_timesteps - 2" because we have "i+1" in the sum_s_t_next
        elif i==qc.num_timesteps - 2:
          exclusion_dict_dest = {'i':i, 's':destination, 't':'None'}
          sum_s_t_curr = sum_s_t_obj(qc, x, i, j, exclusion_dicts=[exclusion_dict_dest], fix_source='None', fix_terminal=v)
          exclusion_dict_dest = {'i':i+1, 's':'None', 't':destination}
          sum_s_t_next = sum_s_t_obj(qc, x, i+1, j, exclusion_dicts=[exclusion_dict_dest], fix_source=v, fix_terminal='None')
        else:
          sum_s_t_curr = sum_s_t_obj(qc, x, i, j, exclusion_dicts='None', fix_source='None', fix_terminal=v)
          sum_s_t_next = sum_s_t_obj(qc, x, i+1, j, exclusion_dicts='None', fix_source=v, fix_terminal='None')
        running_sum = running_sum + (sum_s_t_curr - sum_s_t_next)**2
  return running_sum

def sum_s_t_obj(qc, x, i, j, exclusion_dicts='None', fix_source='None', fix_terminal='None'):
    running_sum_s_t = 0
    for tuple_ix, s_t in enumerate(qc.s_t_tuples):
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
        continue_flag = check_exclusions(i,s,t,exclusion_dicts)
        if continue_flag:
          continue

      if (s,t) in qc.s_t_tuples: 
        ix = get_ix(qc, i, j, s, t)
      else:
        continue

      running_sum_s_t = running_sum_s_t + int(x[ix]) 
    return running_sum_s_t

def check_exclusions(i, s, t, exclusion_dicts):
  continue_flag=False
  for exclusion_dict in exclusion_dicts:
    exclude_i = exclusion_dict['i']    
    exclude_s = exclusion_dict['s']    
    exclude_t = exclusion_dict['t']    
    if exclude_s!='None': 
      if all([i==exclude_i, s==exclude_s]):
        continue_flag=True
        return continue_flag

    if exclude_t!='None': 
      if all([i==exclude_i, t==exclude_t]):
        continue_flag=True
        return continue_flag
  return continue_flag

def sum_i_j_obj(qc, x, s, t):
    running_sum_i_j = 0
    for i in range(qc.num_timesteps):
      for j in range(qc.num_agents):
        ix = get_ix(qc, i,j,s,t)
        running_sum_i_j = running_sum_i_j + int(x[ix]) 
    return running_sum_i_j

def compute_energy(qc, G, counts):
    energy = 0
    total_counts = 0
    for meas, meas_count in counts.items():
        obj_for_meas = boolean_obj_vehicle_routing(qc, G, meas)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts

def invert_counts(counts):
    return {k[::-1]:v for k, v in counts.items()}

def get_black_box_objective(G, p):
    backend = Aer.get_backend('aer_simulator_matrix_product_state')
    #backend.set_options(method='stabilizer')
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(G, beta, gamma)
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


def run_qaoa(G, p):
    # p is the number of QAOA alternating operators
    obj = get_black_box_objective(G, p)
    betas_gammas_p = matlib.repmat([0.81069872, 2.2067517], 1, p)
    res_sample = minimize(obj, betas_gammas_p, method='Nelder-Mead', options={'maxiter':50*p, 'disp': True})
    return res_sample


def get_counts(G, res_sample, p):
    optimal_theta = res_sample['x']
    qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:])
    backend = Aer.get_backend('aer_simulator_matrix_product_state')
    counts = invert_counts(execute(qc, backend).result().get_counts())
    return  counts

def get_optimal_solution_dicts():
    # enumerate all possible optimal bitstrings 
    optimal_solution_dict1={'100010001':1}
    optimal_solution_dict2={'010001100':1}
    optimal_solution_dict3={'001100010':1}
    return optimal_solution_dict1, optimal_solution_dict2, optimal_solution_dict3


def get_paths(G):
    paths=[]
    for agent_o_d in G.origin_destination_tuples:
        origin = agent_o_d[0]
        dest = agent_o_d[1]
        path = nx.dijkstra_path(G, origin, dest)
        paths.append(path)
    return paths

def qc_get_initial_state(qc, G):
    for j,path in enumerate(G.paths):
        for v_ix in range(len(path)-1):
            s=path[v_ix]
            t=path[v_ix+1]
            ix=get_ix(qc, v_ix, j, s, t)
            qc.x(ix)
    return qc

