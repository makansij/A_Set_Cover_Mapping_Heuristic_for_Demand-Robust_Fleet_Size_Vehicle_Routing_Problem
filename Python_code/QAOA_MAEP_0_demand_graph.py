#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages') 

import collections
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
#from qiskit_optimization.algorithms import WarmStartQAOAOptimizer
#from qiskit_optimization.algorithms import MinimumEigenOptimizer, CplexOptimizer
from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
#from main_maep_demand_graph import *
from qaoa_vertex_based import * 
from numberpartitioning import karmarkar_karp
import copy 
from ortools.linear_solver import pywraplp
import pandas as pd
from ortools.graph.python.min_cost_flow import SimpleMinCostFlow
from ortools.sat.python import cp_model
import random

#### Set up circuit for agent subgraph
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
    origin_dest=G_full.origin_destination_tuples[0]
    origin=origin_dest[0]
    dest=origin_dest[1]
    #sparse_pauli_H1 = get_H1_demand_graph(qc, G_full, gamma)
    #sparse_pauli_H3i = get_H3i_demand_graph(qc, G_full, gamma)
    #sparse_pauli_H3ii = get_H3ii_demand_graph(qc, G_full, gamma)
    #sparse_pauli_H3iii = get_H3iii_demand_graph(qc, G_full, gamma)
    #sparse_pauli_H3iv = get_H3iv_demand_graph(qc, G_full, gamma)
    #sparse_pauli_H3v = get_H3v_demand_graph(qc, G_full, gamma)
    #sparse_pauli_H3vi = get_H3vi_demand_graph(qc, G_full, gamma)
    sparse_pauli_H3vii = get_H3vii_demand_graph(qc, G_full, gamma)

    # Here we can add penalties for the different constraints
    sparse_pauli_result = G_full.penalty*(sparse_pauli_H3vii) #sparse_pauli_H1 + sparse_pauli_H3i + sparse_pauli_H3ii + sparse_pauli_H3iii+ sparse_pauli_H3iv+ sparse_pauli_H3v+ sparse_pauli_H3vi + sparse_pauli_H3vii)
    #sparse_pauli_result = G_full.penalty*(sparse_pauli_H1 + sparse_pauli_H3i + sparse_pauli_H3ii+ sparse_pauli_H3iii+ sparse_pauli_H3iv+ sparse_pauli_H3v+ sparse_pauli_H3vi+ sparse_pauli_H3vii)

    sparse_evo = PauliEvolutionGate(sparse_pauli_result.simplify(), time=gamma)
    qc.append(sparse_evo, range(qc.num_qubits))    
    return qc

def get_H1_demand_graph(qc, G_full, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    j=0
    for ix, combo in enumerate(itertools.combinations(G_full.nodes, 2)):
      edge1 = (combo[0], combo[1])
      edge2 = (combo[1], combo[0])
      ix1=get_ix(qc, G_full, j, edge1)
      ix2=get_ix(qc, G_full, j, edge2)

      real_ix1 = total_num_qubits - ix1 - 1
      pauli_string_1 = pauli_string_I[:real_ix1]+'Z' + pauli_string_I[(real_ix1 + 1):]
      sparse_pauli_Z_1 = SparsePauliOp([pauli_string_1], np.array([1]))
      sparse_pauli_Z_1 = 0.5*(sparse_pauli_Z_1 + sparse_pauli_I)

      real_ix2 = total_num_qubits - ix2 - 1
      pauli_string_2 = pauli_string_I[:real_ix2]+'Z' + pauli_string_I[(real_ix2 + 1):]
      sparse_pauli_Z_2 = SparsePauliOp([pauli_string_2], np.array([1]))
      sparse_pauli_Z_2 = 0.5*(sparse_pauli_Z_2 + sparse_pauli_I)
      if ix==0:
        sparse_pauli_result = sparse_pauli_Z_1.compose(sparse_pauli_Z_2)
      else:
        sparse_pauli_result = sparse_pauli_result + sparse_pauli_Z_1.compose(sparse_pauli_Z_2)

    return sparse_pauli_result.simplify()


def get_H3i_demand_graph(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    j=0
    # for each agent, ensure that exactly 1 outgoing arc from its origin is selected
    origin = G.origin_destination_tuples[0][0]
    # for each agent, fix its origin at time 0 from the summation
    sum_s_t_sparse_pauli = get_sum_s_t(qc, G, j, fix_source=origin)

    new_term = sum_s_t_sparse_pauli - sparse_pauli_I
    sparse_pauli_result = new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3ii_demand_graph(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    j=0
    # for each agent, no *incoming* arcs to origin
    origin=G.origin_destination_tuples[0][0]

    # for each agent, sum terminal=origin
    sum_s_t = get_sum_s_t(qc, G, j, fix_terminal=origin)

    sparse_pauli_result = sum_s_t.simplify()

    return sparse_pauli_result.simplify()

def get_H3iii_demand_graph(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    j=0
    # Exactly one incoming arc *to destination* at time n for each agent 
    destination=G.origin_destination_tuples[0][1]

    # for each agent, fix terminal to be destination
    sum_s_t_sparse_pauli = get_sum_s_t(qc, G,  j, fix_terminal=destination)

    new_term = sum_s_t_sparse_pauli - sparse_pauli_I
    sparse_pauli_result = new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3iv_demand_graph(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))

    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    j=0
    origin_dest=G.origin_destination_tuples[0]
    destination = origin_dest[1]
    # for each agent, no outgoing arcs from destination 
    sum_s_t_sparse_pauli = get_sum_s_t(qc, G,  j, fix_source=destination)

    return sparse_pauli_result.simplify()

def get_H3v_demand_graph(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([0]))
    j=0
    origin_dest = G.origin_destination_tuples[0]
    origin = origin_dest[0]
    destination = origin_dest[1]
    for ix,v in enumerate(G.nodes):
      if any([v==origin, v==destination]):
        continue
      else:
        sum_s_t_sparse_pauli = get_sum_s_t(qc, G, j, fix_source=v, fix_terminal='None')
        new_term = (sum_s_t_sparse_pauli.simplify() - sparse_pauli_I)
        sparse_pauli_result = sparse_pauli_result.simplify() + new_term.compose(new_term)

    return sparse_pauli_result.simplify()

def get_H3vi_demand_graph(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([0]))

    j=0
    origin_dest = G.origin_destination_tuples[0]
    origin = origin_dest[0]
    destination = origin_dest[1]
    for ix,v in enumerate(G.nodes):
      if any([v==origin, v==destination]):
        continue
      else:
        sum_s_t_sparse_pauli = get_sum_s_t(qc, G, j, fix_source='None', fix_terminal=v)
        new_term = (sum_s_t_sparse_pauli.simplify() - sparse_pauli_I)
        sparse_pauli_result = sparse_pauli_result.simplify() + new_term.compose(new_term)

    return sparse_pauli_result.simplify()


def get_H3vii_demand_graph(qc, G, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([0]))

    j=0
    origin_dest = G.origin_destination_tuples[0]
    origin = origin_dest[0]
    destination = origin_dest[1]
    for ix,v in enumerate(G.nodes):
      if any([v==origin, v==destination]):
        continue
      else:
        sum_s_t_incoming_sparse_pauli = get_sum_s_t(qc, G,  j, fix_source='None', fix_terminal=v)
  
        sum_s_t_outgoing_sparse_pauli = get_sum_s_t(qc, G, j, fix_source=v, fix_terminal='None')
  
        sparse_pauli_result = sparse_pauli_result.simplify() + (sum_s_t_incoming_sparse_pauli - sum_s_t_outgoing_sparse_pauli) #.compose(sum_s_t_incoming_sparse_pauli - sum_s_t_outgoing_sparse_pauli)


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
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([0]))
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
  origin_dest=G.origin_destination_tuples[0]
  origin=origin_dest[0]
  dest=origin_dest[1]
  #H1 = H1_obj(qc, G, x)
  #H3i = H3i_obj(qc, G, x)
  #H3ii = H3ii_obj(qc, G, x)
  #H3iii = H3iii_obj(qc, G, x)
  #H3iv = H3iv_obj(qc, G, x)
  #H3v = H3v_obj(qc, G, x)
  #H3vi = H3vi_obj(qc, G, x)
  H3vii = H3vii_obj(qc, G, x)
  cost = 0 
  return cost + G.penalty*(H3vii) #H1 + H3i + H3ii+ H3iii+ H3iv+ H3v+ H3vi+ H3vii)
  #return cost + G.penalty*(H1 + H3i+ H3ii+ H3iii + H3iv+ H3v+ H3vi+ H3vii)

def is_feasible_demand_graph(qc, G, x):
  if demand_graph_obj(qc, G, x)==0:
    return True
  return False

def is_optimal_demand_graph_obj_wo_time_3_4_1(qc, G, x):
    optimal_solution_dict = get_optimal_solution_dicts_3_4()
    if x==list(optimal_solution_dict.keys())[0]:
      return True
    return False

def H1_obj(qc, G_full, x):
  # discourage cycles
  running_sum = 0
  j=0
  for ix, combo in enumerate(itertools.combinations(G_full.nodes, 2)):
      edge1 = (combo[0], combo[1])
      edge2 = (combo[1], combo[0])
      ix1=get_ix(qc, G_full, j, edge1)
      ix2=get_ix(qc, G_full, j, edge2)
      new_term = int(x[ix1])*int(x[ix2])
      running_sum = running_sum + new_term
  return running_sum

def H3i_obj(qc, G, x):
  # Exactly one outgoing arc *from its origin* at time 0  
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  j = 0 # only one agent
  sum_outgoing = sum_s_t_obj(qc, G, x, j, fix_source=origin)
  running_sum = running_sum + (sum_outgoing - 1)**2
  return running_sum

def H3ii_obj(qc, G, x):
  # No incoming arcs to origin at time 0 for each agent 
  running_sum = 0
  origin = G.origin_destination_tuples[0][0]
  j = 0 # only one agent
  sum_incoming = sum_s_t_obj(qc, G, x, j, fix_terminal=origin)
  running_sum = running_sum + sum_incoming
  return running_sum

def H3iii_obj(qc, G, x):
  # Exactly one incoming arc *to destination* at time 0  
  running_sum = 0
  dest = G.origin_destination_tuples[0][1]
  j = 0 # only one agent
  sum_incoming = sum_s_t_obj(qc, G, x, j, fix_terminal=dest)
  running_sum = running_sum + (sum_incoming - 1)**2
  return running_sum

def H3iv_obj(qc, G, x):
  # No incoming arcs to origin at time 0 for each agent 
  running_sum = 0
  dest = G.origin_destination_tuples[0][1]
  j = 0 # only one agent
  sum_incoming = sum_s_t_obj(qc, G, x, j, fix_source=dest)
  running_sum = running_sum + sum_incoming
  return running_sum


def H3v_obj(qc, G, x):
  # 0 or 1 outgoing arcs for all vertices except origin destination 
  running_sum = 0
  j = 0
  origin_dest = G.origin_destination_tuples[0]
  origin = origin_dest[0]
  destination = origin_dest[1]
  for v in G.nodes:
    if any([v==origin, v==destination]):
      continue
    else:
      sum_s_t = sum_s_t_obj(qc, G, x, j, fix_source=v, fix_terminal='None')

      running_sum = running_sum + (sum_s_t - 1)**2
  return running_sum

def H3vi_obj(qc, G, x):
  # 0 or 1 incoming arcs for all vertices except origin destination 
  running_sum = 0
  j = 0
  origin_dest = G.origin_destination_tuples[0]
  origin = origin_dest[0]
  destination = origin_dest[1]
  for v in G.nodes:
    if any([v==origin, v==destination]):
      continue
    else:
      sum_s_t = sum_s_t_obj(qc, G, x, j, fix_source='None', fix_terminal=v)

      running_sum = running_sum + (sum_s_t - 1)**2
  return running_sum

def H3vii_obj(qc, G, x):
  # Number incoming arcs = Number outgoing arcs at next timestep for all vertices except origin and destination 
  running_sum = 0
  j=0
  origin_dest = G.origin_destination_tuples[0]
  origin = origin_dest[0]
  destination = origin_dest[1]
  for v in G.nodes:
    if any([v==origin, v==destination]):
      continue
    else:
      sum_s_t_incoming = sum_s_t_obj(qc, G, x, j, fix_source='None', fix_terminal=v)
      sum_s_t_outgoing = sum_s_t_obj(qc, G, x, j,  fix_source=v, fix_terminal='None')

      running_sum = running_sum + (sum_s_t_incoming - sum_s_t_outgoing)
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


def run_qaoa_agent_j(subgraph_agent_j, assigned_arcs, p, initial_path=None, maxiter=None,betas_gammas_init=None, vertex_based_flag=False, relaxed=False, alpha=1.0, xy_mixer=False, dwave=False):
    if vertex_based_flag:
      res_sample = run_qaoa_vertex_based_agent_j(subgraph_agent_j, p, initial_path, maxiter, betas_gammas_init, relaxed, alpha, xy_mixer, dwave)
    else:
      # p is the number of QAOA alternating operators
      obj = get_black_box_objective(subgraph_agent_j, assigned_arcs, p, initial_path)
      if betas_gammas_init:
        betas_gammas_p = betas_gammas_init
      else:
        betas_gammas_p = matlib.repmat([0.81069872, 2.2067517], 1, p)
      if maxiter==None:
        maxiter=80*p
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
    weight_edge_dict, edge_weights = get_weight_edge_dict(G_demand)
    result = karmarkar_karp(edge_weights, num_parts=G_demand.m)
    assigned_arcs = get_assigned_arcs(result.partition, weight_edge_dict, G_demand)
    return assigned_arcs

def get_weight_edge_dict(G):
    weight_edge_dict = {}
    edge_list = list(G.edges)
    edge_weights = []
    for edge in edge_list:
        edge_weight = G.weights_dict[edge]
        edge_weights.append(edge_weight)
        if edge_weight in weight_edge_dict.keys():
            weight_edge_dict[edge_weight] = weight_edge_dict[edge_weight] + [edge]
        else:
            weight_edge_dict[edge_weight] = [edge]
    return weight_edge_dict, edge_weights

def get_assigned_arcs_agent(partition, agent_ix, weight_edge_dict, G):
    edge_weights = partition[agent_ix]
    assigned_arcs_agent = []
    for ix, weight in enumerate(edge_weights):
        new_edge = weight_edge_dict[weight].pop(0)
        assigned_arcs_agent.append(new_edge)
    return weight_edge_dict, assigned_arcs_agent

# for each agent's arcs, grab and edge and delete it from dictionary
def get_assigned_arcs(partition, weight_edge_dict, G):
    assigned_arcs=[]
    for agent_ix in range(G.m):
        assigned_arcs_result =  get_assigned_arcs_agent(partition, agent_ix, weight_edge_dict, G)
        weight_edge_dict = assigned_arcs_result[0]
        assigned_arcs_agent = assigned_arcs_result[1]
        assigned_arcs.append(assigned_arcs_agent)
    return assigned_arcs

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
    eulerian_bool=True 
    if nx.is_eulerian(G_assigned_arcs):
        eulerian_path = list(nx.eulerian_path(G_assigned_arcs, source=None, keys=False))
        # we know it's a circuit, but still need to know what the start and end is
        start_end = (eulerian_path[0][0], eulerian_path[0][0])
    elif nx.has_eulerian_path(G_assigned_arcs):
        eulerian_path = list(nx.eulerian_path(G_assigned_arcs, source=None, keys=False))
        # we know it has eulerian path but still need to know what the start and end is
        start_end = (eulerian_path[0][0], eulerian_path[-1][1])
    else:
        eulerian_bool = False
        start_end = None
    return eulerian_bool, start_end, G_assigned_arcs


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

def get_connecting_arcs(start_end_tuple1, start_end_tuple2):
    arc1=(start_end_tuple1[1], start_end_tuple2[0])
    arc2=(start_end_tuple2[1], start_end_tuple1[0])
    return arc1, arc2

def get_connected_subgraph(ctgs_subgraphs):
    # get "connecting arcs"
    # for each pair of ctgs_subgraphs, with (start1, end1), (start2,end2) connect an arc from  end1 to start2 and end2 start1
    G = nx.DiGraph()
    combos = combinations(ctgs_subgraphs, 2)
    for ix, pair in enumerate(combos):
        existing_edges = list(pair[0].edges) + list(pair[1].edges)
        G.add_edges_from(existing_edges)
        new_connecting_arcs = get_connecting_arcs(pair[0].start_end, pair[1].start_end)
        G.add_edges_from(new_connecting_arcs)
    return G

def get_ctgs_subgraphs_dict(agent_arcs, graph):
    # eventually we will need G_subgraph as input so that we can find ctgs subgraphs using it
    # e.g. we could use Hierholtzer or something
    # for now, each ctgs_subgraph is just a single edge from the assigned arcs
    ctgs_subgraphs_dict = {}
    start_end_dict = {}
    subgraph_weight_dict = {}
    ctgs_subgraphs = get_ctgs_subgraphs(agent_arcs, graph)
    for ix, ctgs_subgraph in enumerate(ctgs_subgraphs):
        ctgs_subgraphs_dict[ix] = ctgs_subgraph
        start_end_dict[ix] = ctgs_subgraph.start_end
        subgraph_weight_dict[ix] = ctgs_subgraph.subgraph_weight
    return ctgs_subgraphs_dict, start_end_dict, subgraph_weight_dict


def get_ctgs_subgraphs(assigned_arcs, graph):
    # first, check if eulerian path exists
    eulerian_bool, start_end, G_assigned_arcs = is_eulerian_path(assigned_arcs)
    if eulerian_bool:
        new_graph = G_assigned_arcs
        new_graph.start_end = start_end

        # add weights
        weights_dict = graph.weights_dict
        new_graph.subgraph_weight = sum([weights_dict[arc] for arc in assigned_arcs])
        return [new_graph]
    else:
        ctgs_subgraphs = []
        #edge_list = sorted(list(copy.deepcopy(assigned_arcs)))
        edge_list = list(assigned_arcs)
        while edge_list!=[]:
            new_graph, edge_list, subgraph_weight = find_new_subgraph(edge_list, graph)
            new_graph.subgraph_weight = subgraph_weight
            ctgs_subgraphs = ctgs_subgraphs + [new_graph]
#             ctgs_subgraphs = merge_subgraphs(ctgs_subgraphs)
        return ctgs_subgraphs

def find_new_subgraph(edge_list, graph):
    start_arc = edge_list[0]
    start = start_arc[0]
    # traverse_arcs_forward
    path_edge_list = traverse_arcs_forward(start_arc, edge_list)
    path_forward = path_edge_list[0]
    edge_list = path_edge_list[1]
    # traverse_arcs_backward
    path_edge_list = traverse_arcs_backward(start_arc, edge_list)
    path_backward = path_edge_list[0]
    edge_list = path_edge_list[1]

    # merge path_forward and path_backward
    new_graph = nx.DiGraph()
    if path_backward == []:
      path = path_forward
    elif path_forward == []:
      path = path_backward 
    else:
      path = path_backward[:-1] + path_forward 
    new_graph.add_edges_from(path)
    # the last node in the path_forward is the end, and first node in path_backward is start
    end = path_forward[-1][1]
    if path_backward == []:
      start = path_forward[0][0]
    else:
      start = path_backward[0][0]
    new_graph.start_end = (start, end)

    # compute total weight of graph
    # add weights
    weights_dict = graph.weights_dict
    subgraph_weight = sum([weights_dict[arc] for arc in list(set(path))])

    return new_graph, edge_list, subgraph_weight


def forward_traverse_all_subpaths(reduced_graph):
    nodes_list = sorted(list(reduced_graph.nodes))
    node_indices=[]
    for ix in nodes_list:
        node = reduced_graph.nodes[ix]
        subpath = node['ctgs_subgraph']
        start_end = node['start_end']
        start = start_end[0]
        end = start_end[1]
        edges_left = list(subpath.edges)
        outgoing_arcs = [edge for edge in edges_left if edge[0]==start]
        start_edge = outgoing_arcs[0]
        path, edges_left = traverse_arcs_forward(start_edge, edges_left)
        if edges_left!=[]:
            #print('edges left is not empty')
            node_indices.append((ix,'edges_left'))
            #return node_indices
        if path[-1][1]!=end:
            #print('end of path is not consistent with end attribute')
            node_indices.append((ix,'end_of_path'))
            #return node_indices
    return node_indices
        
        
def traverse_arcs_forward(start_edge, edges_left, max_cost=np.inf, graph=None):
    # traverse forward as far as possible
    path=[]
    path.append(start_edge)
    prev_edge=start_edge
    outgoing_arcs=[edge for edge in edges_left if edge[0]==prev_edge[1]]
    # if no outgoing arcs from start_edge, then return path with just the start edge
    if outgoing_arcs==[]:
        edges_left.remove(prev_edge)
        return [start_edge], edges_left
    edges_left.remove(prev_edge)
    stop_flag = False
    running_cost = 0
    if graph:
        weights_dict = graph.weights_dict
    while all([not stop_flag, edges_left!=None, running_cost < max_cost]):
        # check if there exists an outgoing arc that is in "edges_left"
        outgoing_arcs=[edge for edge in edges_left if edge[0]==prev_edge[1]]
        if outgoing_arcs==[]:
            stop_flag = True
        else:
            next_arc = outgoing_arcs[0]
            if graph:
                running_cost += weights_dict[next_arc]
                #if (running_cost + weights_dict[next_arc]) >  max_cost:
                #    print('got stopped by max cost')
                #    stop_flag=True
                #    break
                #else:
                #    running_cost += weights_dict[next_arc]
            path.append(next_arc)
            edges_left.remove(next_arc)
            prev_edge = next_arc
    return path, edges_left

def traverse_arcs_backward(start_edge, edges_left):
    # traverse backward as far as possible
    path=[]
    path.append(start_edge)
    prev_edge=start_edge
    # if no incoming args to prev_edge, then return empty path
    incoming_arcs = [edge for edge in edges_left if edge[1]==prev_edge[0]]
    if incoming_arcs==[]:
        return [], edges_left
    
    stop_flag = False
    while not stop_flag and edges_left!=None:
        # check if there exists an incoming arc that is in "edges_left"
        incoming_arcs = [edge for edge in edges_left if edge[1]==prev_edge[0]]
        if incoming_arcs==[]:
            stop_flag = True
        else:
            next_arc = incoming_arcs[0]
            path.insert(0, next_arc)
            edges_left.remove(next_arc)
            prev_edge = next_arc
    return path, edges_left


def get_min(subgraph_agent_j):
    if len(list(subgraph_agent_j.nodes)) != 2:
      raise ValueError('error need exactly 2 nodes to call this method')

    agent_solutions_dict = {}
    nodes_list = list(subgraph_agent_j.nodes)
    node0 = nodes_list[0]
    node1 = nodes_list[1]
    route1_cost = subgraph_agent_j.edges[(node0,node1)]['weight']
    route2_cost = subgraph_agent_j.edges[(node1,node0)]['weight']
    if route1_cost < route2_cost:
      agent_solutions_dict['true_min']=route1_cost
      agent_solutions_dict['true_min_path']= [node0,node1]
      agent_solutions_dict['route_cost']= route1_cost
      agent_solutions_dict['route']= [node0,node1]
    else:
      agent_solutions_dict['true_min']=route2_cost
      agent_solutions_dict['true_min_path']= [node1,node0]
      agent_solutions_dict['route_cost']= route2_cost
      agent_solutions_dict['route']= [node1,node0]
    return agent_solutions_dict


def get_trivial_solution(subgraph_agent_j):
    if len(subgraph_agent_j.nodes) == 1:
        agent_solutions_dict={}
        agent_solutions_dict['true_min']= 0
        agent_solutions_dict['true_min_path']= list(subgraph_agent_j.nodes)
        agent_solutions_dict['route_cost']= 0
        agent_solutions_dict['route']= list(subgraph_agent_j.nodes)
    else:
        agent_solutions_dict = get_min(subgraph_agent_j)
    return agent_solutions_dict


def get_subgraph_agent_j(graph, agent_arcs, warm_start, penalty):
    # add attributes to the nodes that tell us which ctgs path they represent
    ctgs_subgraphs_dict, start_end_dict, subgraph_weight_dict = get_ctgs_subgraphs_dict(agent_arcs, graph)
    # save ctgs_subgraphs_dict

    # get new directed subgraph for agent j
    subgraph_agent_j = nx.DiGraph()
    subgraph_nodes = list(sorted(ctgs_subgraphs_dict.keys()))
    subgraph_agent_j.add_nodes_from(subgraph_nodes)
    subgraph_agent_j.add_edges_from(itertools.permutations(subgraph_nodes, 2))
    nx.set_node_attributes(subgraph_agent_j, ctgs_subgraphs_dict, name='ctgs_subgraph')

    # also set attribute 'start_end' for each node/ctgs subgraph
    # 'start_end' are the start and end nodes in the demand graph
    nx.set_node_attributes(subgraph_agent_j, start_end_dict, name='start_end')
    # add the weights to the arcs:
    weights_dict = graph.weights_dict
    subgraph_agent_j = add_weights(subgraph_agent_j, weights_dict)

    # set subgraph_weights
    nx.set_node_attributes(subgraph_agent_j, subgraph_weight_dict, name='subgraph_weight')

    # inherit the other attributes
    subgraph_agent_j.warm_start = warm_start
    subgraph_agent_j.penalty = penalty

    return subgraph_agent_j


def get_reduced_graph(graph):
    warm_start = False
    penalty = 10
    assigned_arcs = list(graph.edges)
    demand_arcs = list(graph.edges)
    reduced_graph = QAOA_MAEP_0_demand_graph.get_subgraph_agent_j(graph, demand_arcs, warm_start, penalty)
    return reduced_graph


def get_cores(reduced_graph, m):
    sorted_subgraphs = sorted([(ix, reduced_graph.nodes[ix]) for ix in range(len(reduced_graph.nodes))], key=lambda atuple: atuple[1]['subgraph_weight'])
    core_tuples = sorted_subgraphs[-m:]
    non_core_tuples = sorted_subgraphs[:-m]

    core_dict = {}
    for core_tuple in core_tuples:
        node = core_tuple[0]
        core_dict[node] = 1
    for non_core_tuple in non_core_tuples:
        node = non_core_tuple[0]
        core_dict[node] = 0

    nx.set_node_attributes(reduced_graph, core_dict, name='core')
    return reduced_graph, core_tuples, non_core_tuples

def get_all_distances(ix_non_core, core_tuples, weights_dict):
    ix_non_core_start_end_tuple = ix_non_core[1]['start_end']
    non_core_start = ix_non_core_start_end_tuple[0]
    non_core_end = ix_non_core_start_end_tuple[1]
    
    all_distances = {}
    for ix_core in core_tuples:
        ix_core_start_end_tuple = ix_core[1]['start_end']
        core_start = ix_core_start_end_tuple[0]
        core_end = ix_core_start_end_tuple[1]
        if core_start==non_core_end:
          core_to_non_core = 0
        else: 
          core_to_non_core = weights_dict[(core_start, non_core_end)]
        if core_end==non_core_start:
          non_core_to_core = 0
        else:
          non_core_to_core = weights_dict[(core_end, non_core_start)]
        worst_distance = max([core_to_non_core, non_core_to_core])
        all_distances[ix_core[0]] = worst_distance
    return all_distances

def get_worst_case_graph(reduced_graph, G_str):
    # create worst case graph
    worst_case_graph = reduced_graph.to_undirected()

    # modify the weights to be max
    nodes_list = list(worst_case_graph.nodes)
    worst_case_graph.add_nodes_from(nodes_list)
    weights_dict = get_weight_dict(G_str)
    worst_case_weight_dict = {}
    for nodes in itertools.combinations(nodes_list, 2):
        node1 = nodes[0]
        node2 = nodes[1]
        start_end_1 = reduced_graph.nodes[node1]['start_end']
        start_1 = start_end_1[0]
        end_1 = start_end_1[1]
        start_end_2 = reduced_graph.nodes[node2]['start_end']
        start_2 = start_end_2[0]
        end_2 = start_end_2[1]
        if end_1==start_2:
            weight1 = 0
        else:
            weight1 = weights_dict[(end_1,start_2)]
        if end_2==start_1:
            weight2 = 0
        else:
            weight2 = weights_dict[(end_2,start_1)]
        worst_case_weight_dict[nodes] = max(weight1, weight2)
    nx.set_edge_attributes(worst_case_graph, worst_case_weight_dict, name='weight')

    return worst_case_graph

def get_distances(reduced_graph, core_tuples, non_core_tuples, graph):
    cores = [str(atuple[0]) for atuple in core_tuples]
    D_dict = {key: [] for key in cores}
    cores_integers = [atuple[0] for atuple in core_tuples]
    D = pd.DataFrame.from_dict(D_dict)
    # for each non_core_tuple, get distances to all of the core_tuples
    weights_dict = graph.weights_dict
    for ix_non_core in non_core_tuples:
        index = ix_non_core[0]
        all_distances = get_all_distances(ix_non_core, core_tuples, weights_dict)
        new_row = {key: all_distances[key] for key in cores_integers}
        D.loc[index] = new_row.values()

    return D

def get_total_weight_of_non_core_subgraphs(reduced_graph):
    total_weight=0
    for ix in range(len(reduced_graph.nodes)):
        if reduced_graph.nodes[ix]['core'] == 0:
          total_weight += reduced_graph.nodes[ix]['subgraph_weight']
    return total_weight

def get_bin_capacities(capacities):
    return capacities

#def prepare_knapsack_data(reduced_graph):
#    data = {}
#
#    # key corresponds to node index
#    items_dict = {}
#    items_dict[node_ix]['weight'] = 
#
#    # bin indices correspond to agent_ix
#    bin_dict = {}
#
#    data['all_items'] = items_dict
#    data['all_bins'] = bins_dict
#    
#    return data

# add agent_assignments to reduced_graph
def add_agent_assignments(reduced_graph, labels, graph, agents, non_core_tuples, core_tuples):
    
    agent_assignments_dict = {}
    for ix, core_node_ix in enumerate(labels):
        non_core_node = non_core_tuples[ix][0]
        agent_assignments_dict[non_core_node] = agents[core_node_ix] 

    for ix, core_node_tuple in enumerate(core_tuples):
        core_node = core_node_tuple[0]
        agent_assignments_dict[core_node] = agents[ix] 
            
    nx.set_node_attributes(reduced_graph, agent_assignments_dict, name='agent_assigned')
    return reduced_graph
    
def add_agent_assignments_assignment_problem(reduced_graph, solver, x, graph, agents, non_core_tuples, core_tuples):
    num_workers = len(agents)
    num_tasks = len(non_core_tuples)
    # the column index is the core_node_index
    agent_assignments_dict = {}
    for ix,worker in enumerate(range(num_workers)):
        for ix,task in enumerate(range(num_tasks)):
            if solver.BooleanValue(x[worker, task]):
                non_core_node = non_core_tuples[ix][0]
                agent_assignments_dict[non_core_node] = agents[worker]

    for ix, core_node_tuple in enumerate(core_tuples):
        core_node = core_node_tuple[0]
        agent_assignments_dict[core_node] = agents[ix] 
            
    nx.set_node_attributes(reduced_graph, agent_assignments_dict, name='agent_assigned')
    return reduced_graph

def solve_knapsack(reduced_graph, capacities, core_tuples, non_core_tuples, G_str):
    graph = eval('main_maep_demand_graph.G_'+G_str)
    # for now, capacities are in the same order as agent indices

    solver = pywraplp.Solver.CreateSolver('SCIP')
    if solver is None:
        print('SCIP solver unavailable.')

    ### Variables
    # x[i, b] = 1 if item i is packed in bin b.
    x = {}
    non_core_indices = [ix for ix in reduced_graph.nodes if not reduced_graph.nodes[ix]['core']]
    for i in non_core_indices:
        for b in range(graph.m):
            x[i, b] = solver.BoolVar(f'x_{i}_{b}')

    ### Constraints
    # Each item is assigned to at most one bin.
    for i in non_core_indices:
        solver.Add(sum(x[i, b] for b in range(graph.m)) <= 1)
    # The amount packed in each bin cannot exceed its capacity.
    distances_in_order = [reduced_graph.nodes[i]['worst_case_distance'] for i in non_core_indices]
    for b in range(graph.m):
        solver.Add(sum(x[i, b] * distances_in_order[i] for i in non_core_indices) <= capacities[b])

    ### Objective
    # Maximize total value of packed items.  
    # for now values are all = 1
    objective = solver.Objective()
    for i in non_core_indices:
        for b in range(graph.m):
            objective.SetCoefficient(x[i, b], 1)
    objective.SetMaximization()
    return solver, objective, x


def solve_multi_knapsack(size_max, task_sizes):
    data = {}
    data['weights'] = task_sizes
    data['values'] = [1]*len(task_sizes) 
    assert len(data['weights']) == len(data['values'])
    data['num_items'] = len(data['weights'])
    data['all_items'] = range(data['num_items'])

    data['bin_capacities'] = size_max
    data['num_bins'] = len(data['bin_capacities'])
    data['all_bins'] = range(data['num_bins'])

    model = cp_model.CpModel()

    # Variables.
    # x[i, b] = 1 if item i is packed in bin b.
    x = {}
    for i in data['all_items']:
        for b in data['all_bins']:
            x[i, b] = model.NewBoolVar(f'x_{i}_{b}')

    # Constraints.
    # Each item is assigned to at most one bin.
    for i in data['all_items']:
#         model.AddAtMostOne(x[i, b] for b in data['all_bins'])
        model.AddExactlyOne(x[i, b] for b in data['all_bins'])

    # The amount packed in each bin cannot exceed its capacity.
    for b in data['all_bins']:
        model.Add(
            sum(x[i, b] * data['weights'][i]
                for i in data['all_items']) <= data['bin_capacities'][b])

    # Objective.
    # Maximize total value of packed items.
    objective = []
    for i in data['all_items']:
        for b in data['all_bins']:
            objective.append(
                cp_model.LinearExpr.Term(x[i, b], data['values'][i]))
    model.Maximize(cp_model.LinearExpr.Sum(objective))

    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    if status == cp_model.OPTIMAL:
        return True
    else:
        return False

def minimum_cost_flow_problem_graph_jm(n_X, n_C, D, size_min, size_max):
    # Setup minimum cost flow formulation graph
    # Vertices indexes:
    # X-nodes: [0, n(x)-1], C-nodes: [n(X), n(X)+n(C)-1], C-dummy nodes:[n(X)+n(C), n(X)+2*n(C)-1],
    # Artificial node: [n(X)+2*n(C), n(X)+2*n(C)+1-1]

    # Determine min and max sizes if non given
    if size_min is None:
        size_min = np.array([0]*n_C)
    if size_max is None:
        size_max =   np.array([n_X]*n_C) # Number of data points

    for i in range(n_C):
        size_max_i = size_max[i]
        size_min_i = size_min[i]
        if size_max_i < size_min_i:
            raise ValueError("size_max must be greater or equal to size_min")

    # sum of minimums must be less than the number of samples
    if sum(size_min) > n_X:
        raise ValueError("sum of minimums must be less than (or equal to) the number of samples ")
    # sum of max's must be greater than the number of samples
    if sum(size_max) < n_X:
        raise ValueError("sum of maxs must be greater than (or equal to) the number of samples ")

    # Create indices of nodes
    X_ix = np.arange(n_X)
    C_dummy_ix = np.arange(X_ix[-1] + 1, X_ix[-1] + 1 + n_C)
    C_ix = np.arange(C_dummy_ix[-1] + 1, C_dummy_ix[-1] + 1 + n_C)
    art_ix = C_ix[-1] + 1

    # Edges
    t = list(itertools.product(X_ix, C_dummy_ix))
    edges_X_C_dummy = np.array([list(item) for item in t]) # All X's connect to all C dummy nodes (C')
    edges_C_dummy_C = np.stack([C_dummy_ix, C_ix], axis=1)  # Each C' connects to a corresponding C (centroid)
    edges_C_art = np.stack([C_ix, art_ix * np.ones(n_C)], axis=1)  # All C connect to artificial node

    edges = np.concatenate([edges_X_C_dummy, edges_C_dummy_C, edges_C_art])

    # Costs
    costs_X_C_dummy = D.reshape(D.size)
    costs = np.concatenate([costs_X_C_dummy, np.zeros(edges.shape[0] - len(costs_X_C_dummy))])

    # Capacities - can set for max-k
    capacities_C_dummy_C = size_max
    cap_non = n_X  # The total supply and therefore wont restrict flow
    capacities = np.concatenate([
        np.ones(edges_X_C_dummy.shape[0]),
        capacities_C_dummy_C,
        cap_non * np.ones(n_C)
    ])

    # Sources and sinks
    supplies_X = np.ones(n_X)
    # jm_hack change supplies to be different for each cluster
    supplies_C = -1 * np.array(size_min)
    supplies_art = -1 * (n_X - sum(size_min))  # Demand node
    supplies = np.concatenate([
        supplies_X,
        np.zeros(n_C),  # C_dummies
        supplies_C,
        [supplies_art]
    ])

    # All arrays must be of int dtype for `SimpleMinCostFlow`
    edges = edges.astype('int32')
    costs = np.around(costs * 1000, 0).astype('int32')  # Times by 1000 to give extra precision
    capacities = capacities.astype('int32')
    supplies = supplies.astype('int32')

    return edges, costs, capacities, supplies, n_C, n_X


def solve_min_cost_flow(reduced_graph, capacities, core_tuples, non_core_tuples, G_str):
    graph = eval('main_maep_demand_graph.G_'+G_str)
    # for now, capacities are in the same order as agent indices

    solver = pywraplp.Solver.CreateSolver('SCIP')
    if solver is None:
        print('SCIP solver unavailable.')

    ### Variables
    # x[i, b] = 1 if item i is packed in bin b.
    x = {}
    non_core_indices = [ix for ix in reduced_graph.nodes if not reduced_graph.nodes[ix]['core']]
    for i in non_core_indices:
        for b in range(graph.m):
            x[i, b] = solver.BoolVar(f'x_{i}_{b}')

    ### Constraints
    # Each item is assigned to at most one bin.
    for i in non_core_indices:
        solver.Add(sum(x[i, b] for b in range(graph.m)) <= 1)
    # The amount packed in each bin cannot exceed its capacity.
    distances_in_order = [reduced_graph.nodes[i]['worst_case_distance'] for i in non_core_indices]
    for b in range(graph.m):
        solver.Add(sum(x[i, b] * distances_in_order[i] for i in non_core_indices) <= capacities[b])

    ### Objective
    # Maximize total value of packed items.  
    # for now values are all = 1
    objective = solver.Objective()
    for i in non_core_indices:
        for b in range(graph.m):
            objective.SetCoefficient(x[i, b], 1)
    objective.SetMaximization()
    return solver, objective, x


def solve_min_cost_flow_graph(edges, costs, capacities, supplies, n_C, n_X):
    # Instantiate a SimpleMinCostFlow solver.
    min_cost_flow = SimpleMinCostFlow()

    if (edges.dtype != 'int32') or (costs.dtype != 'int32') \
            or (capacities.dtype != 'int32') or (supplies.dtype != 'int32'):
        raise ValueError("`edges`, `costs`, `capacities`, `supplies` must all be int dtype")

    N_edges = edges.shape[0]
    N_nodes = len(supplies)
    # Add each edge with associated capacities and cost
    min_cost_flow.add_arcs_with_capacity_and_unit_cost(edges[:, 0], edges[:, 1], capacities, costs)

    # Add node supplies
    for count, supply in enumerate(supplies):
        min_cost_flow.set_node_supply(count, supply)

    # Find the minimum cost flow between node 0 and node 4.
    if min_cost_flow.solve() != min_cost_flow.OPTIMAL:
        raise Exception('There was an issue with the min cost flow input.')

    # Assignment
    labels_M = np.array([min_cost_flow.flow(i) for i in range(n_X * n_C)]).reshape(n_X, n_C).astype('int32')

    labels = labels_M.argmax(axis=1)
    return labels

def display_solution(status, objective, x, reduced_graph, graph):
    non_core_indices = [ix for ix in reduced_graph.nodes if not reduced_graph.nodes[ix]['core']]
    if status == pywraplp.Solver.OPTIMAL:
        print(f'Total packed value: {objective.Value()}')
        total_weight = 0
        distances_in_order = [reduced_graph.nodes[i]['worst_case_distance'] for i in non_core_indices]
        for b in range(graph.m):
            print(f'Bin {b}')
            bin_weight = 0
            bin_value = 0
            for i in non_core_indices:
                if x[i, b].solution_value() > 0:
                    print(
                        f"Reduced graph node {i} with weight (worst case distance): {distances_in_order[i]} was assigned to agent {b}"
                    )
                    bin_weight += distances_in_order[i]
                    bin_value += 1
            print(f'Packed bin weight: {bin_weight}')
            print(f'Packed bin value: {bin_value}\n')
            total_weight += bin_weight
        print(f'Total packed weight: {total_weight}')
    else:
        print('The problem does not have an optimal solution.')


def get_ctgs_subgraph_assignments(data, x):
    # item indices should match indices for cores/non_cores
    agent_subgraph_assignments = {}
    for b in data['all_bins']:
        ctgs_subgraph_list = []
        for i in data['all_items']:
            if x[i, b].solution_value() > 0:
                ctgs_subgraph_list.append(i)
        agent_subgraph_assignments[b] = ctgs_subgraph_list
    return agent_subgraph_assignments

def get_agent_ix_max_agent_ix_min_indices(solutions_dict):
    max_cost = 0 
    min_cost = np.inf
    solutions_dict_items = []
    for atuple in solutions_dict.items():
      if any([atuple[0]=='elapsed_time', atuple[0]=='elapsed_preproc_time']):
        continue
      else:
        solutions_dict_items.append(atuple)
    
    for atuple in solutions_dict_items:
        if atuple[1]['total_cost'] > max_cost:
            agent_ix_max_cost = atuple[0] 
            agent_max_cost = atuple[1]['total_cost']
            max_cost = agent_max_cost
        if atuple[1]['total_cost'] < min_cost:
            agent_ix_min_cost = atuple[0] 
            agent_min_cost = atuple[1]['total_cost']
            min_cost = agent_min_cost
    return agent_ix_max_cost, agent_max_cost, agent_ix_min_cost, agent_min_cost


def rebalance_capacitated(solutions_dict, size_min, size_max, agent_ix_max_cost, agent_ix_min_cost, reduced_graph, c, r):
    agent_total_costs = [solutions_dict[ix]['total_cost'] for ix in solutions_dict.keys()]
    agent_indices = [ix for ix in solutions_dict.keys()]
    agent_total_costs_dict = dict(zip(agent_indices, agent_total_costs))
    agents_cost_avg = np.mean(agent_total_costs)
    agents_below = {key:value for (key, value) in agent_total_costs_dict.items() if value <= agents_cost_avg}
    agents_above = {key:value for (key, value) in agent_total_costs_dict.items() if value >= agents_cost_avg}
    #sorted_subgraphs = sorted([(ix, reduced_graph.nodes[ix]) for ix in range(len(reduced_graph.nodes))], key=lambda atuple: atuple[1]['ctgs_subgraph'].subgraph_weight)
    sorted_subgraphs = sorted([(ix, reduced_graph.nodes[ix]) for ix in range(len(reduced_graph.nodes))], key=lambda atuple: atuple[1]['subgraph_weight'])
    task_sizes = [atuple[1]['subgraph_weight'] for atuple in sorted_subgraphs if not atuple[1]['core']]  
    # get relative drifts
    relative_drifts = get_relative_drifts(agent_total_costs_dict, agents_cost_avg)

    for agent_above_tuple in agents_above.items():
        agent_ix = agent_above_tuple[0]
        relative_drift = relative_drifts[agent_ix]
        # change by (curr_num_nodes - 1)*d
        agent_subgraph_nodes = [ix for ix in list(reduced_graph.nodes) if reduced_graph.nodes[ix]['agent_assigned']==agent_ix]
        size_max[agent_ix] = size_max[agent_ix] - c*(relative_drift)
        if size_max[agent_ix] < 0:
          size_max[agent_ix] = 0
    print('size_min ', size_min)
    print('size_max ', size_max)

    return size_min, size_max


def rebalance(solutions_dict, size_min, size_max, agent_ix_max_cost, agent_ix_min_cost, reduced_graph, c, r, assignment):
    agent_total_costs = [solutions_dict[ix]['total_cost'] for ix in solutions_dict.keys()]
    agent_indices = [ix for ix in solutions_dict.keys()]
    agent_total_costs_dict = dict(zip(agent_indices, agent_total_costs))
    agents_cost_avg = np.mean(agent_total_costs)
    agents_below = {key:value for (key, value) in agent_total_costs_dict.items() if value <= agents_cost_avg}
    agents_above = {key:value for (key, value) in agent_total_costs_dict.items() if value >= agents_cost_avg}
    #sorted_subgraphs = sorted([(ix, reduced_graph.nodes[ix]) for ix in range(len(reduced_graph.nodes))], key=lambda atuple: atuple[1]['ctgs_subgraph'].subgraph_weight)
    sorted_subgraphs = sorted([(ix, reduced_graph.nodes[ix]) for ix in range(len(reduced_graph.nodes))], key=lambda atuple: atuple[1]['subgraph_weight'])
    task_sizes = [atuple[1]['subgraph_weight'] for atuple in sorted_subgraphs if not atuple[1]['core']]  
    # get relative drifts
    relative_drifts = get_relative_drifts(agent_total_costs_dict, agents_cost_avg)

    for agent_above_tuple in agents_above.items():
        agent_ix = agent_above_tuple[0]
        relative_drift = relative_drifts[agent_ix]
        # change by (curr_num_nodes - 1)*d
        agent_subgraph_nodes = [ix for ix in list(reduced_graph.nodes) if reduced_graph.nodes[ix]['agent_assigned']==agent_ix]
        if assignment:
          size_max[agent_ix] = size_max[agent_ix] - c*(relative_drift)
        else:
          curr_num_nodes = len(agent_subgraph_nodes)
          size_max[agent_ix] = size_max[agent_ix] - c*(relative_drift)*(curr_num_nodes - 1)
        if size_max[agent_ix] < 0:
          size_max[agent_ix] = 0

    ## sort the agents in agents_below reverse=True -> descending order
    agents_below_sorted = {k: v for k, v in sorted(agents_below.items(), key=lambda item: item[1], reverse=False)}
    agents_below_sorted_items_list = list(agents_below_sorted.items())

    ## Make sure sum of maxs >= num non-core-nodes, and if not, then increase size_max starting at least burdened agent
    if assignment:
        lower_limit = get_total_weight_of_non_core_subgraphs(reduced_graph)
    else:
        lower_limit= len(list(reduced_graph.nodes))-len(size_min)
    if assignment:
      feasible = solve_multi_knapsack(size_max, task_sizes)
      if any([sum(size_max) < lower_limit, not feasible]):
        n = 0
        residual =  lower_limit - sum(size_max)
        stop_flag = False
        while not stop_flag:
            ix = n%len(agents_below_sorted_items_list)
            agent_ix = agents_below_sorted_items_list[ix][0]
            size_max[agent_ix] = size_max[agent_ix] + float(residual)/len(agents_below_sorted_items_list)+1
            # make sure multiple knapsack has a solution
            feasible = solve_multi_knapsack(size_max, task_sizes)
            if feasible:
              stop_flag=True
            n += 1

    elif sum(size_max) < lower_limit:
      n = 0
      residual = lower_limit - sum(size_max)
      while sum(size_max) < lower_limit:
          ix = n%len(agents_below_sorted_items_list)
          agent_ix = agents_below_sorted_items_list[ix][0]
          size_max[agent_ix] = size_max[agent_ix] + 1
          n += 1

    print('size_min ', size_min)
    print('size_max ', size_max)
    # Check for infeasible size_min,size_max pairs, and set size_max=size_min if so 
    for agent_ix in range(len(size_min)):
      if size_max[agent_ix] < size_min[agent_ix]:
        size_max[agent_ix] = size_min[agent_ix]
    return size_min, size_max

def get_relative_drifts(agent_total_costs_dict, agents_cost_avg):
    relative_drifts = {}
    for atuple in agent_total_costs_dict.items():
        agent_ix = atuple[0]
        total_cost = atuple[1]
        relative_drift = np.abs(total_cost - agents_cost_avg)/agents_cost_avg
        relative_drifts[agent_ix] = relative_drift 
    return relative_drifts
    

def compute_subgraph_nodes_cost(subgraph):
    subgraph_nodes_cost=0
    for node in list(subgraph.nodes):
        subgraph_nodes_cost += subgraph.nodes[node]['subgraph_weight']
    return subgraph_nodes_cost


def solve_assignment_problem(costs, num_workers, num_tasks, task_sizes, size_max):
    # Model
    model = cp_model.CpModel()

    # Variables
    x = {}
    for worker in range(num_workers):
        for task in range(num_tasks):
            x[worker, task] = model.NewBoolVar(f'x[{worker},{task}]')

    # Constraints
    # each worker must have total burden less than size_max
    for worker in range(num_workers):
        model.Add( sum(task_sizes[task] * x[worker, task] for task in range(num_tasks)) <= size_max[worker])

    # Each task is assigned to exactly one worker.
    for task in range(num_tasks):
        model.AddExactlyOne(x[worker, task] for worker in range(num_workers))

    # Objective
    objective_terms = []
    for worker in range(num_workers):
        for task in range(num_tasks):
            objective_terms.append(costs[worker][task] * x[worker, task])
    model.Minimize(sum(objective_terms))

    # Solve
    solver = cp_model.CpSolver()
    status = solver.Solve(model)

    # Print solution
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        print(f'Total cost = {solver.ObjectiveValue()}\n')
    #    for worker in range(num_workers):
    #        for task in range(num_tasks):
    #            if solver.BooleanValue(x[worker, task]):
    #                print(f'Worker {worker} assigned to task {task}.' +
    #                      f' Cost = {costs[worker][task]}')
    else:
        print('No solution found.')
    
    return x, solver

def get_distance_matrix(G):
    # Objective that minimizes distance
    N = len(G.nodes)
    D = np.empty((N, N))
    nodes_list = sorted(list(G.nodes))
    indices = list(range(len(nodes_list)))
    # itertools.combinations should always return same order if the input is sorted: https://stackoverflow.com/questions/53112861/
    indices_list = list(itertools.combinations(indices, 2))
    for ix_1, ix_2 in indices_list:
        u = nodes_list[ix_1]
        v = nodes_list[ix_2]

        # going from u -> v
        value = G.edges[(u, v)]['weight']
        D[ix_1, ix_2] = value

        # going from v -> u
        value = G.edges[(v, u)]['weight']
        D[ix_2, ix_1] = value
    return D, nodes_list

def modify_distance_matrix(D):
    m,n = np.shape(D)
    D = np.concatenate([np.zeros((m, 1)), D], axis=1)
    D = np.concatenate([np.zeros((1, n+1)), D], axis=0)
    return D

def solve_tsp(G):
    """Simple Travelling Salesperson Problem (TSP) between cities."""
    
    from ortools.constraint_solver import routing_enums_pb2
    from ortools.constraint_solver import pywrapcp
    
    # get route in terms of nodes in reduced graph
    def get_route_from_nodes_list(routes, nodes_list):
        red_graph_nodes = []
        route = routes[0][1:-1]
        for ix, node in enumerate(route):
            next_red_graph_node=nodes_list[node-1]
            red_graph_nodes.append(next_red_graph_node)
        return red_graph_nodes
    
    
    def create_data_model(G):
        """Stores the data for the problem."""
        data = {}
        D, nodes_list = get_distance_matrix(G)
        D = D.astype('int32')
        D = modify_distance_matrix(D)
        data['distance_matrix'] = D
        data['num_vehicles'] = 1
        data['depot'] = 0
        return data, nodes_list
    
    
    def print_solution(manager, routing, solution):
        """Prints solution on console."""
        print('Objective: {} miles'.format(solution.ObjectiveValue()))
        index = routing.Start(0)
        plan_output = 'Route for vehicle 0:\n'
        route_distance = 0
        while not routing.IsEnd(index):
            plan_output += ' {} ->'.format(manager.IndexToNode(index))
            previous_index = index
            index = solution.Value(routing.NextVar(index))
            route_distance += routing.GetArcCostForVehicle(previous_index, index, 0)
        plan_output += ' {}\n'.format(manager.IndexToNode(index))
        print(plan_output)
        plan_output += 'Route distance: {}miles\n'.format(route_distance)
    
    def get_route_and_distance(manager, routing, solution):
        """Prints solution on console."""
        print('Objective: {} miles'.format(solution.ObjectiveValue()))
        index = routing.Start(0)
        plan_output = 'Route for vehicle 0:\n'
        route_distance = 0
        node_ix_list = []
        while not routing.IsEnd(index):
            plan_output += ' {} ->'.format(manager.IndexToNode(index))
            previous_index = index
            index = solution.Value(routing.NextVar(index))
            route_distance += routing.GetArcCostForVehicle(previous_index, index, 0)
            node_ix_list.append(manager.IndexToNode(index))
        plan_output += ' {}\n'.format(manager.IndexToNode(index))
        print(plan_output)
        plan_output += 'Route distance: {}miles\n'.format(route_distance)
        return node_ix_list
    
    
    def get_routes(solution, routing, manager):
        """Get vehicle routes from a solution and store them in an array."""
        # Get vehicle routes and store them in a two dimensional array whose
        # i,j entry is the jth location visited by vehicle i along its route.
        routes = []
        for route_nbr in range(routing.vehicles()):
            index = routing.Start(route_nbr)
            route = [manager.IndexToNode(index)]
        while not routing.IsEnd(index):
            index = solution.Value(routing.NextVar(index))
            route.append(manager.IndexToNode(index))
        routes.append(route)
        return routes
    
    def main(G):
        """Entry point of the program."""
        # Instantiate the data problem.
        data, nodes_list = create_data_model(G)
        
        # Create the routing index manager.
        manager = pywrapcp.RoutingIndexManager(len(data['distance_matrix']), data['num_vehicles'], data['depot'])
    
        # Create Routing Model.
        routing = pywrapcp.RoutingModel(manager)
    
        def distance_callback(from_index, to_index):
            """Returns the distance between the two nodes."""
            # Convert from routing variable Index to distance matrix NodeIndex.
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)
            return data['distance_matrix'][from_node][to_node]
    
        transit_callback_index = routing.RegisterTransitCallback(distance_callback)
    
        # Define cost of each arc.
        routing.SetArcCostEvaluatorOfAllVehicles(transit_callback_index)
    
        # Setting first solution heuristic.
        search_parameters = pywrapcp.DefaultRoutingSearchParameters()
        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC)
    
        # Solve the problem
        solution = routing.SolveWithParameters(search_parameters)
    
        if solution:
            routes = get_routes(solution, routing, manager)
        else:
            solution = None
            routes = None
            print('no solution found')
    
        return solution, routes, nodes_list

    solution, routes, nodes_list = main(G)
    route = get_route_from_nodes_list(routes, nodes_list)
    return route

def check_oversized_subgraph_node(solutions_dict, agent_ix_max_cost, reduced_graph):
    max_cost_nodes = [ix for ix in list(reduced_graph.nodes) if reduced_graph.nodes[ix]['agent_assigned']==agent_ix_max_cost]
    if len(max_cost_nodes)==1:
        # sanity check
        max_cost_node=max_cost_nodes[0]
        if not reduced_graph.nodes[max_cost_node]['core']:
            raise ValueError('max cost node should be a core. something is wrong')
        else:
            return True
    return False
        
def compute_max_cost(solutions_dict, agent_ix_max_cost, max_cost_node):
    agent_keys = list(filter(lambda item: type(item)==int, list(solutions_dict.keys())))
    total_cost = sum([solutions_dict[ix]['total_cost'] for ix in agent_keys])
    m = len(agent_keys)
    max_core_cost = (total_cost - solutions_dict[agent_ix_max_cost]['total_cost'])/(m-1)
    max_non_core_cost = (solutions_dict[agent_ix_max_cost]['total_cost'] - max_core_cost)/(m-1)
    return max_core_cost, max_non_core_cost


def get_attribute_dicts(nodes_dict):
    nodes_dict_keys = nodes_dict.keys()
    ctgs_subgraphs_dict = dict(zip(nodes_dict_keys, [node_dict['ctgs_subgraph'] for node_dict in nodes_dict.values()]))
    start_end_dict = dict(zip(nodes_dict_keys, [node_dict['start_end'] for node_dict in nodes_dict.values()]))
    subgraph_weight_dict = dict(zip(nodes_dict_keys, [node_dict['subgraph_weight'] for node_dict in nodes_dict.values()]))
    cores_dict = dict(zip(nodes_dict_keys, [node_dict['core'] for node_dict in nodes_dict.values()]))
    agent_assigned_dict = dict(zip(nodes_dict_keys, [node_dict['agent_assigned'] for node_dict in nodes_dict.values()]))
    
    return ctgs_subgraphs_dict, start_end_dict, subgraph_weight_dict, cores_dict, agent_assigned_dict

def get_new_reduced_graph(reduced_graph, nodes_dict, graph):
    subgraph_nodes = nodes_dict.keys()
    reduced_graph.add_nodes_from(subgraph_nodes)
    reduced_graph.add_edges_from(itertools.permutations(reduced_graph.nodes, 2))
    ctgs_subgraphs_dict, start_end_dict, subgraph_weight_dict, cores_dict, agent_assigned_dict = get_attribute_dicts(nodes_dict)

    nx.set_node_attributes(reduced_graph, ctgs_subgraphs_dict, name='ctgs_subgraph')
    nx.set_node_attributes(reduced_graph, start_end_dict, name='start_end')
    nx.set_node_attributes(reduced_graph, subgraph_weight_dict, name='subgraph_weight')
    nx.set_node_attributes(reduced_graph, cores_dict, name='core')
    nx.set_node_attributes(reduced_graph, agent_assigned_dict, name='agent_assigned')

    weights_dict = graph.weights_dict
    subgraph_agent_j = add_weights(reduced_graph, weights_dict)

    return reduced_graph

def reduce_oversized_demand_subpath_num_agents(reduced_graph, graph):
    # get largest subgraph
    # mostly same as agent_ix_max_cost, except:
    # In this case the goal is to make at least "m" subpaths, by maximizing the minimum size of subpaths
    print('to be implemented')
    return reduced_graph


def reduce_oversized_demand_subpath(solutions_dict, agent_ix_max_cost, reduced_graph, graph):
    if not check_oversized_subgraph_node(solutions_dict, agent_ix_max_cost, reduced_graph):
        return reduced_graph
    else:
        print('running reduce_oversized_demand_subpath....')
        max_cost_nodes = [ix for ix in list(reduced_graph.nodes) if reduced_graph.nodes[ix]['agent_assigned']==agent_ix_max_cost]
        max_cost_node = max_cost_nodes[0]
        ctgs_subgraph = reduced_graph.nodes[max_cost_node]['ctgs_subgraph']
        start_end = reduced_graph.nodes[max_cost_node]['start_end']
        start = start_end[0]

        max_core_cost, max_non_core_cost = compute_max_cost(solutions_dict, agent_ix_max_cost, max_cost_node)
        edges_left = list(ctgs_subgraph.edges)
        m = len(solutions_dict.keys())
        nodes_dict = {}        
        
        # first, add largest subgraph node
        agent_ix = agent_ix_max_cost
        node_ix = max_cost_node
        core = 1
        max_cost = max_core_cost
        outgoing_arcs = [edge for edge in edges_left if edge[0]==start]
        start_edge = outgoing_arcs[0]

        new_nodes_dict = {}
        # create new subgraph
        path, edges_left = traverse_arcs_forward(start_edge, edges_left, max_cost, graph)
        end = path[-1][1]

        # create new graph, and add other things to new_nodes_dict
        new_graph = nx.DiGraph()
        new_graph.add_edges_from(list(path))
        weights_dict = graph.weights_dict
        subgraph_weight = sum([weights_dict[arc] for arc in list(set(path))])

        new_nodes_dict['ctgs_subgraph'] = new_graph
        new_nodes_dict['start_end'] = (start, end)
        new_nodes_dict['subgraph_weight'] = subgraph_weight
        new_nodes_dict['agent_assigned'] = agent_ix
        new_nodes_dict['core'] = core
        nodes_dict[node_ix] = new_nodes_dict

        # For next iteration, we need start=end
        start = end
        agent_ix += 1
        while edges_left != []:
            agent_ix = agent_ix%m
            node_ix = max(list(reduced_graph.nodes)) + 1
            core = 0
            max_cost = max_non_core_cost
        
            outgoing_arcs = [edge for edge in edges_left if edge[0]==start]
            start_edge = outgoing_arcs[0]

            new_nodes_dict = {}
            path, edges_left = traverse_arcs_forward(start_edge, edges_left, max_cost, graph)
            end = path[-1][1]
            # For next iteration, we need start=end
            start = end

            new_graph = nx.DiGraph()
            new_graph.add_edges_from(list(path))
            weights_dict = graph.weights_dict
            subgraph_weight = sum([weights_dict[arc] for arc in list(set(path))])

            new_nodes_dict['ctgs_subgraph'] = new_graph
            new_nodes_dict['start_end'] = (start, end)
            new_nodes_dict['subgraph_weight'] = subgraph_weight
            new_nodes_dict['agent_assigned'] = agent_ix
            new_nodes_dict['core'] = core
            nodes_dict[node_ix] = new_nodes_dict
            node_ix += 1
            agent_ix += 1

        # sanity check:  make sure end of last ctgs_subgraph = end of original
        end = start_end[1]
        new_reduced_graph = get_new_reduced_graph(reduced_graph, nodes_dict, graph)
        return new_reduced_graph

#def get_closest_core(core_tuples, non_core_tuple, D):
#    min_distance = np.infty
#    for ix, core_tuple in enumerate(core_tuples):
#        core_node = core_tuple[0]
#        col = str(core_tuple[0])
#        row = non_core_tuple[0]
#        distance = D[col].loc[row]
#        if distance < min_distance:
#            min_distance = distance
#            closest_core = core_node
#            closest_core_ix = ix
#    return closest_core_ix, closest_core

def get_closest_core(core_tuples, non_core_tuple, D, cores_tried):
    min_distance = np.infty
    for ix, core_tuple in enumerate(core_tuples):
        core_node = core_tuple[0]
        if core_node in cores_tried:
            continue
        else:
            col = str(core_tuple[0])
            row = non_core_tuple[0]
            distance = D[col].loc[row]
            if distance < min_distance:
                min_distance = distance
                closest_core = core_node
                closest_core_ix = ix
    return closest_core_ix, closest_core

def has_capacity(closest_core_ix, non_core_tuple, size_max, curr_sizes):
    subgraph_weight = non_core_tuple[1]['subgraph_weight']
    curr_size = curr_sizes[closest_core_ix]
    # estimate the cost by average virtual arc cost
    if (curr_size + subgraph_weight) > size_max[closest_core_ix]:
        return False
    return True

def get_agent_ix_of_closest_core_with_available_capacity(size_max, non_core_tuple, D, core_tuples, curr_sizes, graph):
    # ix corresponds to the agent, since we maintain the same order of core_tuples throughout
    cores_tried = []
    converged = False
    while not converged:
        # 5th time through it barfs
        closest_core_ix, closest_core = get_closest_core(core_tuples, non_core_tuple, D, cores_tried)
        if has_capacity(closest_core_ix, non_core_tuple, size_max, curr_sizes):
          converged = True
        else:
            cores_tried.append(closest_core)
        # if none of them have capacity, then assign to closest TODO: Change this so that it gets assigned to the one with highest size_max
        if sorted(cores_tried)==sorted([core_tuple[0] for core_tuple in core_tuples]):
            cores_tried = []
            # assign to one that has capacity
            #for ix, core_tuple in enumerate(core_tuples):
            #  if has_capacity(ix, non_core_tuple, size_max, curr_sizes):
            #    converged = True
            closest_core_ix, closest_core = get_closest_core(core_tuples, non_core_tuple, D, cores_tried)
            break
    return closest_core_ix, closest_core 

def get_agent_ix_of_closest_core(non_core_tuple, D, core_tuples):
    # ix corresponds to the agent, since we maintain the same order of core_tuples throughout
    cores_tried = []
    closest_core_ix, closest_core = get_closest_core(core_tuples, non_core_tuple, D, cores_tried)
    return closest_core_ix, closest_core

def get_initial_clusters(non_core_tuples, core_tuples, D, reduced_graph):
    agent_assignments_dict = {}
    for non_core_tuple in non_core_tuples:
        closest_core_ix, closest_core = get_agent_ix_of_closest_core(non_core_tuple, D, core_tuples)
        non_core_node = non_core_tuple[0]
        agent_assignments_dict[non_core_node] = closest_core_ix
    for ix, core_node_tuple in enumerate(core_tuples):
        core_node = core_node_tuple[0]
        agent_assignments_dict[core_node] = ix
        
    nx.set_node_attributes(reduced_graph, agent_assignments_dict, name='agent_assigned')
    return reduced_graph

def solve_clustering(non_core_tuples, core_tuples, D, size_max, reduced_graph, solutions_dict, graph):
    curr_sizes = [core_tuple[1]['subgraph_weight'] for core_tuple in core_tuples]
    agent_assignments_dict = {}
    for ix, core_node_tuple in enumerate(core_tuples):
        core_node = core_node_tuple[0]
        agent_assignments_dict[core_node] = ix
    for non_core_tuple in non_core_tuples:
        closest_core_ix, closest_core = get_agent_ix_of_closest_core_with_available_capacity(size_max, non_core_tuple, D, core_tuples, curr_sizes, graph)
        non_core_node = non_core_tuple[0]
        agent_assignments_dict[non_core_node] = closest_core_ix
        curr_sizes[closest_core_ix] += non_core_tuple[1]['subgraph_weight']
        # curr_sizes[closest_core_ix] += ((graph.a_v + graph.b_v)/10.0) + non_core_tuple[1]['subgraph_weight']
        
    nx.set_node_attributes(reduced_graph, agent_assignments_dict, name='agent_assigned')
    return reduced_graph

def get_curr_total_costs(solutions_dict):
    agent_total_costs = [solutions_dict[ix]['total_cost'] for ix in solutions_dict.keys()]
    return agent_total_costs

def get_curr_sizes(reduced_graph, core_tuples):
    curr_sizes=[]
    for agent_ix,core_tuple in enumerate(core_tuples):
        curr_size = sum([reduced_graph.nodes[ix]['subgraph_weight'] for ix in reduced_graph.nodes if reduced_graph.nodes[ix]['agent_assigned']==agent_ix])
        curr_sizes.append(curr_size)
    return curr_sizes

#def solve_clustering(non_core_tuples, core_tuples, D, size_max, reduced_graph, curr_sizes, solutions_dict, c):
#    agent_assignments_dict={}
#    agent_total_costs = [solutions_dict[ix]['total_cost'] for ix in solutions_dict.keys()]
#    agent_indices = [ix for ix in solutions_dict.keys()]
#    agent_total_costs_dict = dict(zip(agent_indices, agent_total_costs))
#    agents_cost_avg = np.mean(agent_total_costs)
#    agents_below = {key:value for (key, value) in agent_total_costs_dict.items() if value <= agents_cost_avg}
#    agents_above = {key:value for (key, value) in agent_total_costs_dict.items() if value >= agents_cost_avg}
#    agents_below_sorted = {k: v for k, v in sorted(agents_below.items(), key=lambda item: item[1], reverse=False)}
#    relative_drifts = get_relative_drifts(agent_total_costs_dict, agents_cost_avg)
#
#    for agent_above_tuple in agents_above.items():
#        agent_ix = agent_above_tuple[0]
#        relative_drift = relative_drifts[agent_ix]
#        num_residual_subpaths = c*relative_drift
#
#        assigned_subpaths = [(ix,reduced_graph.nodes[ix]) for ix in reduced_graph.nodes if reduced_graph.nodes[ix]['agent_assigned']==agent_ix]
#        assigned_cores = [atuple for atuple in assigned_subpaths if atuple[1]['core']==1]
#        assigned_non_cores = [atuple for atuple in assigned_subpaths if atuple[1]['core']==0]
#        core_tuple_1 = assigned_cores[0]
#        if assigned_non_cores==[]:
#            converged = True
#        else:
#            converged = False
#        k = 0
#        converged = False
#        while not converged: 
#            non_core_tuple = assigned_non_cores[k]
#            for agent_below_tuple in enumerate(agents_below_sorted):
#                agent_ix_2 = agent_below_tuple[0]
#
#                assigned_subpaths = [(ix,reduced_graph.nodes[ix]) for ix in reduced_graph.nodes if reduced_graph.nodes[ix]['agent_assigned']==agent_ix_2]
#                assigned_cores = [atuple for atuple in assigned_subpaths if atuple[1]['core']==1]
#                assigned_non_cores = [atuple for atuple in assigned_subpaths if atuple[1]['core']==0]
#                core_tuple_2 = assigned_cores[0]
#                row = non_core_tuple[0]
#                col_1 = str(core_tuple_1[0])
#                distance_1 = D[col_1].loc[row]
#                col_2 = str(core_tuple_2[0])
#                distance_2 = D[col_2].loc[row]
#                if distance_2 < distance_1:
#                    if has_capacity(agent_ix_2, non_core_tuple, size_max, curr_sizes):
#                        non_core_node = non_core_tuple[0]
#                        agent_assignments_dict[non_core_node] = agent_ix_2
#            k += 1            
#            if k >= num_residual_subpaths:
#                converged = True
#            if k >= len(assigned_non_cores):
#                converged = True
#    nx.set_node_attributes(reduced_graph, agent_assignments_dict, name='agent_assigned') 
#    return reduced_graph

def get_new_graph(V,E,m,a,b,a_v,b_v):
    ### graph G_new_graph
    G_new_graph = nx.DiGraph()

    if E > V*(V-1):
        raise ValueError('Too many edges for that number of vertices')
        
    G_new_graph.complete_graph_arcs = list(itertools.permutations(list(range(V)), 2))
    
    def generate_edges(V, complete_graph_arcs, E):
        edges = []
        converged = False

        while not converged:
            new_edge = complete_graph_arcs[random.randint(0,len(complete_graph_arcs)-1)]
            if new_edge[0]==new_edge[1] or new_edge in edges:
                continue
            else:
                edges.append(new_edge)
            if len(edges) >= E:
                converged = True
        return edges
    
    demand_arcs = generate_edges(V, G_new_graph.complete_graph_arcs, E)
    G_new_graph.add_edges_from(demand_arcs)
    G_new_graph.edge_list = list(G_new_graph.edges)

    G_new_graph.weights = [random.randint(a_v,b_v) for p in range(len(G_new_graph.complete_graph_arcs))]
    G_new_graph.weights_dict = dict(zip(G_new_graph.complete_graph_arcs, G_new_graph.weights))
    # overwrite the weight with random value between 1 and 5 for all demand arcs
    for item in G_new_graph.weights_dict.items():
        if item[0] in G_new_graph.edge_list:
            G_new_graph.weights_dict[item[0]] = random.randint(a,b) 
    G_new_graph.m = m
    G_new_graph.a = a
    G_new_graph.b = b
    G_new_graph.a_v = a_v    
    G_new_graph.b_v = b_v    
    return G_new_graph

def get_initial_values(G, assignment, capacitated, non_core_tuples, core_tuples, D, reduced_graph):
    # This is for finding a feasible solution
    if assignment:
        size_max, task_sizes = get_initial_values_assignment(G, assignment, capacitated, reduced_graph)
    elif capacitated:
        size_max, task_sizes = get_initial_values_capacitated(G, assignment, capacitated, reduced_graph)
    else:
        size_max, task_sizes  = get_initial_values_min_cost_flow(G, assignment, capacitated, non_core_tuples)
    return size_max, task_sizes

def get_initial_values_assignment(G, assignment, capacitated, reduced_graph):
    lower_limit = get_total_weight_of_non_core_subgraphs(reduced_graph)
    size_max = np.round([float(lower_limit)/G.m]*G.m).astype('int32')
    # make sure task_sizes are same order as non_core_nodes
    sorted_subgraphs = sorted([(ix, reduced_graph.nodes[ix]) for ix in range(len(reduced_graph.nodes))], key=lambda atuple: atuple[1]['subgraph_weight'])
    task_sizes = [atuple[1]['subgraph_weight'] for atuple in sorted_subgraphs if not atuple[1]['core']]
    stop_flag = False
    print('solving multi-knapsack to get feasible size_max')
    size_max = np.array(size_max).astype('int32')
    task_sizes = np.array(task_sizes).astype('int32')
    feasible = solve_multi_knapsack(size_max, task_sizes)
    if not feasible:
      while not stop_flag:
        size_max = [size_max[ix]*1.5 for ix  in range(len(size_max))]
        size_max = np.array(size_max).astype('int32')
        # make sure multiple knapsack has a solution
        feasible = solve_multi_knapsack(size_max, task_sizes)
        if feasible:
          stop_flag = True 

    return size_max, task_sizes

def get_initial_values_capacitated(G, assignment, capacitated, reduced_graph):
    # estimate size max 
    subgraph_weights = [reduced_graph.nodes[ix]['subgraph_weight'] for ix in range(len(reduced_graph.nodes))]
    avg_num_subgraphs = float(len(subgraph_weights)/G.m)
    avg_subgraph_weight = (float(sum(subgraph_weights))/len(subgraph_weights))
    avg_virtual_arc_cost = float(G.a_v + G.b_v)/G.m
    size_max = [avg_subgraph_weight + (avg_virtual_arc_cost*(avg_num_subgraphs-1))*1.5]*G.m
    task_sizes = None
    return size_max, task_sizes

def get_initial_values_min_cost_flow(G, assignment, capacitated, non_core_tuples):
    num_non_core_nodes = len(list(non_core_tuples))
    size_max = np.round([num_non_core_nodes]*G.m).astype('int32')
    task_sizes = None 
    return size_max, task_sizes

def get_parameters(G, redoversized, assignment, capacitated):
    if assignment:
        c = 10
        r = 0.1
    elif capacitated:
        c = 10
        r = 0.1
    else:
        c = 1
        r = 0.1
    return c, r


def get_new_subpath(G, end_vertices, weights_dict, subpath_size):
    end_vertices = []
    new_subpath = []
    i = 0
    V = G.V
    #while not converged:
    start_vertex = random.randint(0, V-1)
    #    if start_vertex not in end_vertices:
    #        converged = True
    curr_size = 0
    while curr_size < subpath_size:
        # prevent self-loops
        converged = False
        while not converged:
            end_vertex = random.randint(0, V-1)
            if start_vertex != end_vertex:
                converged = True

        if (start_vertex, end_vertex) in weights_dict.keys():
            new_weight = weights_dict[(start_vertex, end_vertex)]
        else:
            new_weight = random.randint(G.a, G.b)
            weights_dict[(start_vertex, end_vertex)] = new_weight
        curr_size += new_weight
        new_subpath.append((start_vertex, end_vertex))
        start_vertex = copy.deepcopy(end_vertex)
    return new_subpath, weights_dict, end_vertices


def get_demand_graph_uniform_subpaths(G, subpath_size, num_subpaths):
    end_vertices = []
    weights_dict = {}
    subpaths = []
    for k in range(num_subpaths):
        new_subpath, weights_dict, end_vertices = get_new_subpath(G, end_vertices, weights_dict, subpath_size)
        subpaths.append(new_subpath)

    for subpath in subpaths:
        for edge in subpath:
            G.add_edges_from([edge])
            G.add_nodes_from([edge[0],edge[1]])
    G.weights_dict = weights_dict
    G.complete_graph_arcs = list(itertools.permutations(list(G.nodes), 2))
    for arc in G.complete_graph_arcs:
        if arc in G.weights_dict.keys():
            continue
        else:
            G.weights_dict[arc] = random.randint(G.a_v, G.b_v)
    return G, subpaths


def get_ctgs_subgraphs_dict_uniform_paths(G, subpaths):
    ctgs_subgraphs_dict = {}
    subgraph_weight_dict = {}
    start_end_dict = {}
    for ix, subpath in enumerate(subpaths):

        subpath_network = nx.DiGraph()
        subpath_network.add_edges_from(subpath)
        
        subgraph_weight_dict[ix] = sum([G.weights_dict[arc] for arc in subpath])
        ctgs_subgraphs_dict[ix] = subpath_network
        start_end_dict[ix] = (subpath[0][0], subpath[len(subpath)-1][1])
        
    return ctgs_subgraphs_dict, G.weights_dict, start_end_dict, subgraph_weight_dict

def get_reduced_graph_with_attributes(ctgs_subgraphs_dict, weights_dict, start_end_dict, subgraph_weight_dict):
    # get new directed subgraph for agent j
    reduced_graph = nx.DiGraph()
    subgraph_nodes = list(sorted(ctgs_subgraphs_dict.keys()))
    reduced_graph.add_nodes_from(subgraph_nodes)
    reduced_graph.add_edges_from(itertools.permutations(subgraph_nodes, 2))   
    nx.set_node_attributes(reduced_graph, ctgs_subgraphs_dict, name='ctgs_subgraph')
    nx.set_node_attributes(reduced_graph, start_end_dict, name='start_end')
    nx.set_node_attributes(reduced_graph, subgraph_weight_dict, name='subgraph_weight')
    reduced_graph.weights_dict = weights_dict 
    return reduced_graph


def get_reduced_graph_uniform_paths(G, subpath_size, num_subpaths):

    demand_graph, subpaths = get_demand_graph_uniform_subpaths(G, subpath_size, num_subpaths)
    ctgs_subgraphs_dict, G.weights_dict, start_end_dict, subgraph_weight_dict = get_ctgs_subgraphs_dict_uniform_paths(demand_graph, subpaths)
    reduced_graph = get_reduced_graph_with_attributes(ctgs_subgraphs_dict, G.weights_dict, start_end_dict, subgraph_weight_dict)

    reduced_graph.m = G.m 
    reduced_graph.a = G.a 
    reduced_graph.b = G.b 
    reduced_graph.a_v = G.a_v 
    reduced_graph.b_v = G.b_v 
    reduced_graph = add_weights(reduced_graph, G.weights_dict)
    return reduced_graph

def run_brute_force(G):
    start = time.time()
    solutions_dict = {}
    agents = list(range(G.m))
    best_solutions_dict = {}
    min_max_agent_cost = np.inf
    elapsed_preproc_time = end_preproc_time - start_preproc_time
    running_time = 0 
    timeout = time.time()
    max_time = 21600 # 21600 seconds is 6 hours 
    partitions = get_partitions(G)
    for partition in partitions:
      for partition in partitions:
        reduced_graph = add_agent_assignments_assignment_problem(reduced_graph, solver, x, G, agents, non_core_tuples, core_tuples)
        elapsed_time_after_tsp = time.time() - start_time_after_tsp
        running_time = running_time + elapsed_time_before_tsp + max_agent_tsp_time + elapsed_time_after_tsp
        curr_time = time.time()
        if (curr_time - timeout) > max_time:
          print(' max_time was exceeded:  ', curr_time)
          converged = True
    total_time = elapsed_preproc_time + running_time
    best_solutions_dict['elapsed_time'] = total_time
    best_solutions_dict['elapsed_preproc_time'] = elapsed_preproc_time
    agent_ix_max_cost, agent_max_cost, agent_ix_min_cost, agent_min_cost = get_agent_ix_max_agent_ix_min_indices(best_solutions_dict)
    print('best solution found has objective value of ', agent_max_cost)
    print('and elapsed time was  ', total_time)
    print('This solution is for parameters ', ' assignment =', assignment, ' redoversized = ', redoversized, '  capacitated = ', capacitated)
    return best_solutions_dict

def sorted_k_partitions(seq, k):
    """Returns a list of all unique k-partitions of `seq`.

    Each partition is a list of parts, and each part is a tuple.

    The parts in each individual partition will be sorted in shortlex
    order (i.e., by length first, then lexicographically).

    The overall list of partitions will then be sorted by the length
    of their first part, the length of their second part, ...,
    the length of their last part, and then lexicographically.
    """
    n = len(seq)
    groups = []  # a list of lists, currently empty

    def generate_partitions(i):
        if i >= n:
            yield list(map(tuple, groups))
        else:
            if n - i > k - len(groups):
                for group in groups:
                    group.append(seq[i])
                    yield from generate_partitions(i + 1)
                    group.pop()

            if len(groups) < k:
                groups.append([seq[i]])
                yield from generate_partitions(i + 1)
                groups.pop()

    result = generate_partitions(0)

    # we don't need the output sorted for now
#     # Sort the parts in each partition in shortlex order
#     result = [sorted(ps, key = lambda p: (len(p), p)) for ps in result]
#     # Sort partitions by the length of each part, then lexicographically.
#     result = sorted(result, key = lambda ps: (*map(len, ps), ps))

    return result

def get_agent_path(arc_list, G):
    agent_path = [arc_list[0]]
    prev_arc = arc_list[0]
    path_cost = G.weights_dict[prev_arc]
    arc_list = arc_list[1:]
    arc_list_mutable = copy.deepcopy(arc_list)
    ix = 0
    while arc_list_mutable!=[]:
        arc = arc_list[ix]
        # if arc is not in arc_list_mutable then must have been an intermediate arc that was already removed
        if arc not in arc_list_mutable:
            continue
        if ix != 0:
            prev_ix = len(agent_path) - 1
            prev_arc = agent_path[prev_ix]
        if prev_arc[1] != arc[0]:
            # if the intermediate arc between these consecutive arcs, is a demand arc then take it and remove from arc_list_mutable
            intermediate_arc = (prev_arc[1], arc[0])
            if intermediate_arc in arc_list_mutable:
                arc_list_mutable.remove(intermediate_arc)
                path_cost = path_cost + G.weights_dict[intermediate_arc] + G.weights_dict[arc]
            else:
                path_cost = path_cost + G.virtual_weights_dict[intermediate_arc] + G.weights_dict[arc]
            agent_path.extend([intermediate_arc, arc])
        else:
            path_cost += G.weights_dict[arc]
            agent_path.append(arc)
        arc_list_mutable.remove(arc)
        ix += 1
            
    return agent_path, path_cost

def get_agent_objective_value(agent_partition, G):
    # try all orderings
    min_path_cost = np.inf
    all_orderings = list(itertools.permutations(agent_partition))
    for arc_list in all_orderings:
        arc_list=list(arc_list)
        agent_path, path_cost = get_agent_path(arc_list, G)
        if path_cost < min_path_cost:
            min_path = agent_path
            min_path_cost = path_cost 
    return min_path, min_path_cost
    
def run_brute_force(G):
    m = G.m
    partitions = list(sorted_k_partitions(list(G.edges), m))
    partition_objective_values = []
    partition_paths = []
    for p in partitions:
        max_agent_cost = 0
        for agent_ix in range(m):
            agent_partition = list(p[agent_ix])
            agent_min_path, agent_min_path_cost = get_agent_objective_value(agent_partition, G)
            if agent_min_path_cost > max_agent_cost:
                max_agent_cost = agent_min_path_cost
                max_agent_path = agent_min_path
        partition_objective_values.append(max_agent_cost)
        partition_paths.append(max_agent_path)
    return partition_objective_values, partition_paths

if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 QAOA_MAEP_0_demand_graph.py  --graph 3_4_1 --arc_indices 0 2 9  --warm_start --penalty 10 --p 1'
    parser = argparse.ArgumentParser(description='run maep vehicle routing.')
    parser.add_argument('--graph', type=str, default='', help='which graph? ')
    parser.add_argument('--arc_indices', nargs='+', default='', help=' which arc indices are assigned to this agent? ')
    parser.add_argument('--warm_start', action=argparse.BooleanOptionalAction)
    parser.add_argument('--penalty', type=int, default=1, help='penalty ')
    parser.add_argument('--p', type=int, default=1, help=' circuit depth ')
    parser.add_argument('--agent_ix', type=int, default=0, help=' agent index ')
    parser.add_argument('--vertex_based', action=argparse.BooleanOptionalAction)
    parser.add_argument('--relaxed', action=argparse.BooleanOptionalAction)
    parser.add_argument('--alpha', type=float, default=1.0, help=' alpha ')
    parser.add_argument('--xy_mixer', action=argparse.BooleanOptionalAction)
    parser.add_argument('--dwave', action=argparse.BooleanOptionalAction)

    args = parser.parse_args()
    warm_start = args.warm_start
    penalty = args.penalty
    graph = args.graph
    p = args.p
    agent_ix = args.agent_ix
    arc_indices = args.arc_indices
    vertex_based_flag = args.vertex_based
    relaxed = args.relaxed
    alpha = args.alpha
    xy_mixer = args.xy_mixer
    dwave = args.dwave

    # get the **full graph** which is the scenario we're running this for
    if graph=='imbalanced':
      G = G_imbalanced
    if graph=='imbalanced_2':
      G = G_imbalanced_2
    if graph=='imbalanced_3':
      G = G_imbalanced_3
    if graph=='imbalanced_4':
      G = G_imbalanced_4
    if graph=='200_2000_50':
      G = G_200_2000_50
    if graph=='100_2000_20':
      G = G_100_2000_20
    if graph=='200_2000_50g_1_5_10_500':
      G = G_200_2000_50g_1_5_10_500
    if graph=='200_2000_50g_1_5_10_50':
      G = G_200_2000_50g_1_5_10_50
    if graph=='200_2000_50g_1_5_40_50':
      G = G_200_2000_50g_1_5_40_50
    if graph=='30_60_5_1_5_10_500':
      G = G_30_60_5_1_5_10_500
    if graph=='30_60_5_1_5_10_50':
      G = G_30_60_5_1_5_10_50
    if graph=='30_60_5_1_5_40_50':
      G = G_30_60_5_1_5_40_50
    if graph=='100_2000_20_1_5_10_500':
      G = G_100_2000_20_1_5_10_500
    if graph=='100_2000_20_1_5_10_50':
      G = G_100_2000_20_1_5_10_50
    if graph=='100_2000_20_1_5_40_50':
      G = G_100_2000_20_1_5_40_50
    if graph=='100_2000_20_new':
      G = G_100_2000_20_new
    if graph=='30_60_5':
      G = G_30_60_5
    if graph=='30_60_5_new':
      G = G_30_60_5_new
    if graph=='20_60_5':
      G = G_20_60_5
    if graph=='realistic':
      G = G_realistic
    if graph=='10_5_1_non_homo':
      G = G_10_5_1_non_homo
    if graph=='16_8_1':
      G = G_16_8_1
    if graph=='16_8_1_non_homo':
      G = G_16_8_1_non_homo
    if graph=='16_8_1_pairs':
      G = G_16_8_1_pairs
    if graph=='8_4_1':
      G = G_8_4_1
    if graph=='8_4_1_non_homo':
      G = G_8_4_1_non_homo
    if graph=='8_4_2_non_homo':
      G = G_8_4_2_non_homo
    if graph=='4_2_1':
      G = G_4_2_1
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
    subgraph_agent_j = get_subgraph_agent_j(graph, assigned_arcs, warm_start, penalty)
    # add weights as attributes
    weight_dict = get_weight_dict(graph)
    subgraph_agent_j = add_weights(subgraph_agent_j, weight_dict)
   
    one_arc_flag = False
    # if only one arc, then nothing to optimize 
    if len(subgraph_agent_j.nodes)==1:
      one_arc_flag = True
    
    all_arcs_flag=False  
    if not subgraph_agent_j.warm_start:
      initial_path = None
      if not one_arc_flag:
        origin = list(subgraph_agent_j.nodes)[0]
        dest = list(subgraph_agent_j.nodes)[1]
      else:
        origin=list(subgraph_agent_j.nodes)[0]
        dest=list(subgraph_agent_j.nodes)[0]
    else:
      initial_path = get_initial_path(assigned_arcs)
      if set(initial_path)==set(assigned_arcs):
        all_arcs_flag=True  

      if not one_arc_flag:
        origin = initial_path[0][0]
        dest = initial_path[-1][1]
      else:
        origin=list(subgraph_agent_j.nodes)[0]
        dest=list(subgraph_agent_j.nodes)[0]

    origin_dest_tuple = [(origin, dest)]
    subgraph_agent_j.origin_destination_tuples = origin_dest_tuple

    maxiter=80*p

    network_name=str(graph)
    directory = 'demand_graph_'+network_name+'/'

    ##### Create directory if doesn't exist
    if not os.path.isdir(directory):
        os.mkdir(directory)

    # pickle the arc assignment
    with open(directory+'maep_0_demand_graph_assigned_arcs_p='+str(p)+'_'+str(graph)+'_warm_start='+str(subgraph_agent_j.warm_start)+'_penalty='+str(subgraph_agent_j.penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'.pickle', 'wb') as file_:
      cloudpickle.dump(assigned_arcs, file_)

    # pickle the initial_path
    with open(directory+'maep_0_demand_graph_initial_path_p='+str(p)+'_'+network_name+'_warm_start='+str(subgraph_agent_j.warm_start)+'_penalty='+str(subgraph_agent_j.penalty)+'_agent_ix='+str(agent_ix)+'_relaxed='+str(relaxed)+'.pickle', 'wb') as file_:
      cloudpickle.dump(initial_path, file_)

    if all_arcs_flag:
      res_sample = 0
    if one_arc_flag:
      print('one_arc_flag = True, not running QAOA')
      res_sample = assigned_arcs
    else:
      res_sample = run_qaoa_agent_j(subgraph_agent_j, assigned_arcs, p, initial_path, maxiter=maxiter, betas_gammas_init=None, vertex_based_flag=vertex_based_flag, relaxed=relaxed, alpha=alpha, xy_mixer=xy_mixer, dwave=dwave)

    file_name = directory+'maep_0_demand_graph_res_sample_p='+str(p)+'_'+network_name+'_agent_ix='+str(agent_ix)+'_warm_start='+str(warm_start)+'_penalty='+str(penalty)+'_vertex_based='+str(vertex_based_flag)+'_relaxed='+str(relaxed)+'_alpha='+str(alpha)+'_xy_mixer='+str(xy_mixer)+'_dwave='+str(dwave)+'.pickle'

    with open(file_name, 'wb') as file_:
        cloudpickle.dump(res_sample, file_)
 
