#!/usr/bin/env python
# coding: utf-8

# In[1]:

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

# In[54]:


def compute_indices(counter, i, j, bitstring_i, bitstring_j, num_encoding_bits):
    start = counter*num_encoding_bits*2
    full_string = bitstring_i+bitstring_j
    indices_list = []
    for i, elm in enumerate(full_string):
        if elm=='1':
            indices_list.append(start+i)
    return indices_list
    
# In[55]:


def zero_padding(bitstring_i, bitstring_j, num_encoding_bits):
    bitstring_i = '0'*(num_encoding_bits-len(bitstring_i))+ bitstring_i
    bitstring_j = '0'*(num_encoding_bits-len(bitstring_j))+ bitstring_j
    return bitstring_i, bitstring_j
    
def get_bitstring(a, b):
    return "{0:b}".format(int(a)), "{0:b}".format(int(b))

def get_input_list(G):
    # returns a list of indices where the input qubit should be flipped to =1.
    AM_list = nx.adjacency_matrix(G)
    AM_arr = np.asarray(AM_list.todense())
    num_row, num_col = np.shape(AM_arr)
    num_vertices = len(G.nodes)
    num_encoding_bits = int(np.round(np.log2(num_vertices)))

    input_list_indices = []
    counter = 0
    for i in range(num_row):
        for j in range(num_col):
            if AM_arr[i,j] == 1:
                bitstring_i, bitstring_j = get_bitstring(i,j)
                bitstring_i, bitstring_j = zero_padding(bitstring_i, bitstring_j, num_encoding_bits)
                #import pdb
                #pdb.set_trace()
                indices_list = compute_indices(counter, i, j, bitstring_i, bitstring_j, num_encoding_bits)
                input_list_indices = input_list_indices + indices_list
                counter += 1
    return input_list_indices
                                
def set_input_qubits(qc, G):
   
    # set all input qubits to 0
    qc.reset(range(qc.num_qubits))
    
    input_list_indices = get_input_list(G)
    input_list_indices = list(filter(lambda x: x< qc.num_input_qubits, input_list_indices))
    qc.x(input_list_indices)
    return qc

def qc_reuse_input_qubits(qc, G, arc_ix):
    qc.reset(range(qc.num_input_qubits))
    bitstring = get_bitstring_for_arc_ix(qc, G, arc_ix)
    for ix,bit in enumerate(bitstring):
        if bit=='1':
            qc.x(ix)
    return qc

def get_bitstring_for_arc_ix(qc, G, arc_ix):
    AM_list = nx.adjacency_matrix(G)
    AM_arr = np.asarray(AM_list.todense())
    num_row, num_col = np.shape(AM_arr)
    num_vertices = len(G.nodes)
    num_encoding_bits = int(np.round(np.log2(num_vertices)))

    input_list_indices = []
    counter = 0
    for i in range(num_row):
        for j in range(num_col):
            if AM_arr[i,j] == 1:
                bitstring_i, bitstring_j = get_bitstring(i,j)
                bitstring_i, bitstring_j = zero_padding(bitstring_i, bitstring_j, num_encoding_bits)
                if counter == arc_ix:
                    bitstring= bitstring_i+bitstring_j
                    return bitstring
                counter += 1
    return 'something wrong'


def reset_circuit(G):
    # Input qubits
    num_vertices = len(G.nodes)
    # number of timesteps corresponds to number vertices visited
    num_timesteps = 2
    # TODO:  set = number of edges, for now, just 2 arcs
    num_arcs = 1 # len(G.edges)
    num_encoding_bits = int(np.round(np.log2(num_vertices)))
    # number of nonzero entries in AM = number of arcs
    # ==== reuse_input qubits
    #num_input_qubits = 2*num_encoding_bits*num_arcs
    num_input_qubits = 2*num_encoding_bits

    # solution qubits
    num_agents = 1
    num_soln_qubits = num_agents*num_timesteps*num_encoding_bits

    # one "set" of ancillas for each arc
    # TODO: Can we reuse ancillas?
    num_ancilla_qubits = (num_timesteps-1)*num_arcs*2*num_encoding_bits*num_agents

    # set up circuit
    num_qubits = num_input_qubits + num_soln_qubits + num_ancilla_qubits
    num_classical = num_soln_qubits
    qc = QuantumCircuit(num_qubits, num_classical)

    qc.num_agents = num_agents
    qc.num_timesteps = num_timesteps
    qc.num_arcs = num_arcs
    qc.num_ancilla_qubits = num_ancilla_qubits
    qc.num_classical = num_classical
    qc.num_encoding_bits = num_encoding_bits
    qc.num_input_qubits = num_input_qubits
    qc.num_soln_qubits = num_soln_qubits
    qc.num_vertices = num_vertices
    return qc

# ### Utility functions

# In[68]:


def set_ancillas(qc, qbit, val):
    if val==0:
        pass
    elif val==1:
        qc.x(qbit)
    else:
        print('val is not 0 or 1')
    return qc


# In[69]:


def bitwise_or(qc, q1, q2, result_bit):
    # OR
    # If the first bit is 1, flip the result bit to 1. Otherwise, leave it as 0.
    qc.cx(q1, result_bit)
    # If the second bit is 1, flip the result bit again (to 0 if the first is 1, or 1 if the first is 0). Otherwise, leave it as-is.
    qc.cx(q2, result_bit)
    # If both bits are 1, flip the result bit one more time.
    qc.ccx(q1, q2, result_bit)
    return qc

def bitwise_xnor(qc, q1, q2, result_bit):
    qc.cx(q1, q2)
    qc.cx(q2, result_bit)
    qc.cx(q1, q2)
    qc.x(result_bit)
    qc.barrier()
    return qc

# In[70]:


def and_btwn(qc, btwn_bits, gamma):
    # generate all combinations
    # if combination has even length it's positive, odd length - negative
    num_btwn_bits = len(btwn_bits)
    factor = 1.0/(2**num_btwn_bits)
    for num_bits in range(num_btwn_bits + 1):
        for bits in itertools.combinations(btwn_bits, num_bits):
            constant_factor = factor*gamma
            qc = apply_n_qubit_rz_gate(qc, bits, constant_factor)
    return qc


# In[71]:


def apply_n_qubit_rz_gate(qc, bits, constant_factor):
    constant_factor = constant_factor.real
    num_bits = len(bits)
    if num_bits==0:
        return qc
    elif num_bits==1:
        qc.rz(2*constant_factor, bits[-1])
        return qc
    # our convention is that whatever the last bit is in the list of bits - we use that as the qubit where we apply Rz.
    rz_bit = bits[-1]
    for bit in bits[:-1]:
        # cx from bit to rz_bit
        qc.cx(bit, rz_bit)
    reversed_bits = bits[-2::-1]
    qc.rz(2*constant_factor, rz_bit)
    for bit in reversed_bits:
        # cx from bit to rz_bit
        qc.cx(bit, rz_bit)
    return qc
        


# In[72]:


def append_z_term(qc, q1, constant_factor):
    qc.rz(constant_factor, q1)

def append_zz_term(qc, q1, q2, constant_factor):
    qc.cx(q1, q2)
    qc.rz(constant_factor, q2)
    qc.cx(q1, q2)


# In[73]:


def get_AND_btwn_qubits(qc, qubits):
    # this does an AND between qubits
    arg_len = len(qubits)
    terms = []
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for ix in qubits:
        real_ix = total_num_qubits - ix - 1
        pauli_string = pauli_string_I[:real_ix]+'Z' + pauli_string_I[(real_ix + 1):]
        sparse_pauli_Z = SparsePauliOp([pauli_string], np.array([1]))
        sparse_pauli_term = sparse_pauli_I - sparse_pauli_Z
        sparse_pauli_result = sparse_pauli_result.compose(sparse_pauli_term)
    constant = 1/(2**arg_len)
    sparse_pauli_result = constant*sparse_pauli_result
    return sparse_pauli_result.simplify()

def get_OR_btwn_sparse_paulis(qc, sparse_paulis):
    # generate Hamiltonian for the OR between functions represented by the sparse Paulis in the list
    terms = []
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for pauli in sparse_paulis:
        term = sparse_pauli_I - pauli
        sparse_pauli_result = sparse_pauli_result.compose(term)
    sparse_pauli_result = sparse_pauli_I - sparse_pauli_result
    # 1-Pi(1-x)
    return sparse_pauli_result.simplify()

def get_qubits(qc, agent_ix, timestep, arc_ix):
    num_encoding_bits = qc.num_encoding_bits
    num_arcs = qc.num_arcs
    ancilla_starting_ix = qc.num_input_qubits + qc.num_soln_qubits
    agent_starting_ix = (qc.num_timesteps - 1)*(2*num_encoding_bits)*num_arcs*agent_ix
    timestep_starting_ix = timestep*(2*num_encoding_bits)*num_arcs
    arc_starting_ix = arc_ix*(2*num_encoding_bits)
    return [ancilla_starting_ix + agent_starting_ix  + timestep_starting_ix + arc_starting_ix + i for i in range(2*num_encoding_bits)]

def qc_combine_AND_and_OR(qc, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for agent_ix in range(qc.num_agents):
        # num_timesteps= number of vertices visited, so num_timesteps-1 = number of edges traversed
        for timestep in range(qc.num_timesteps-1):
            terms = []
            for arc_ix in range(qc.num_arcs):
                qubits_arc_ix = get_qubits(qc, agent_ix, timestep, arc_ix)
                term = get_AND_btwn_qubits(qc, qubits_arc_ix)
                terms.append(term)
            # take product of terms to get OR
            sparse_pauli_or = get_OR_btwn_sparse_paulis(qc, terms)
            # take product with accumulated terms in sparse_pauli_result to get AND for all timesteps
            sparse_pauli_result = sparse_pauli_result.compose(sparse_pauli_or)
    sparse_pauli_result = sparse_pauli_result.simplify()
    sparse_evo = PauliEvolutionGate(sparse_pauli_result, time=gamma)
    qc.append(sparse_evo, range(qc.num_qubits))    
    qc.barrier()
    return qc

def qc_combine_AND_and_OR_RZn(qc, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for agent_ix in range(qc.num_agents):
        # num_timesteps= number of vertices visited, so num_timesteps-1 = number of edges traversed
        for timestep in range(qc.num_timesteps-1):
            terms = []
            for arc_ix in range(qc.num_arcs):
                qubits_arc_ix = get_qubits(qc, agent_ix, timestep, arc_ix)
                term = get_AND_btwn_qubits(qc, qubits_arc_ix)
                terms.append(term)
            # take product of terms to get OR
            sparse_pauli_or = get_OR_btwn_sparse_paulis(qc, terms)
            # take product with accumulated terms in sparse_pauli_result to get AND for all timesteps
            sparse_pauli_result = sparse_pauli_result.compose(sparse_pauli_or)
    sparse_pauli_result = sparse_pauli_result.simplify()

    qc = qc_add_sparse_pauli_to_circuit(qc, sparse_pauli_result, gamma)
    qc.barrier()
    return qc

# ### Cost Operator
# "with" => bitwise operation
# "btwn" => aggregate operation



def qc_XNOR_with_AM_entry(qc, G, gamma):
    # use quantum equivalent of classical logic for AND between input qubits and solution qubits
    # for each timestep, compare 2*num_encoding_bits for pair of vertices for timesteps i and i+1
    # for each timestep, we compare with all the arcs
    # for each arc, we compare 2*num_encoding_bits
    num_encoding_bits = qc.num_encoding_bits
    # number of qubits between q1 and q2 is number of input qubits
    for timestep in range(qc.num_timesteps - 1):
        for arc_ix in range(qc.num_arcs):
            # ==== reuse_input qubits
            qc = qc_reuse_input_qubits(qc, G, arc_ix)
            for bit in range(2*num_encoding_bits):
                # ==== reuse_input qubits
                #start_ix = 2*num_encoding_bits*arc_ix
                start_ix = 0 # 2*num_encoding_bits
                q1 = start_ix + bit
                q2 = qc.num_input_qubits + timestep*num_encoding_bits + bit
                starting_ancilla_ix = qc.num_input_qubits*timestep
                result_bit = qc.num_input_qubits + qc.num_soln_qubits + starting_ancilla_ix + start_ix + bit
                qc = bitwise_xnor(qc, q1, q2, result_bit)
            qc.barrier()
    return qc

def qc_add_sparse_pauli_to_circuit(qc, sparse_pauli_result, gamma):
    qc.barrier()
    paulis = sparse_pauli_result.paulis
    coeffs = sparse_pauli_result.coeffs

    for pauli, coeff in zip(paulis, coeffs):
        bits = get_bits(qc, pauli)
        constant = gamma*coeff
        qc = apply_n_qubit_rz_gate(qc, bits, constant)
    return qc
        
def get_bits(qc, pauli):
    bits = []
    for ix, elm in enumerate(pauli):
        if str(elm)=='Z':
            bits.append(ix)
    return bits


def qc_AND_btwn_encoding_bits(qc, gamma):
    # TODO: when we do multiple timesteps, shift the index to start at the correct pair of vertices
    num_encoding_bits=qc.num_encoding_bits
    # for each arc, we apply the and between
    for i in range(qc.num_arcs):
        btwn_bits = []
        start_ix = qc.num_input_qubits + qc.num_soln_qubits + i*2*num_encoding_bits
        for bit in range(2*num_encoding_bits):
            btwn_bits.append(start_ix + bit)
        qc = and_btwn(qc, btwn_bits, gamma)
    qc.barrier()
    return qc

def get_cost_operator_circuit(qc, G, gamma):
    qc = qc_XNOR_with_AM_entry(qc, G, gamma)
    #qc = get_AND_btwn_agents(qc, gamma)
    #qc = qc_combine_AND_and_OR(qc, gamma)
    qc = qc_combine_AND_and_OR_RZn(qc, gamma)
    # reset the ancillas
    qc.reset(range(qc.num_input_qubits + qc.num_soln_qubits, qc.num_qubits))
    return qc

def get_OR_btwn_arcs(qc, agent_ix, timestep):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    terms = []
    for arc_ix in range(qc.num_arcs):
        qubits_arc_ix = get_qubits(qc, agent_ix, timestep, arc_ix)
        term = get_AND_btwn_qubits(qc, qubits_arc_ix)
        terms.append(term)
        # take product of terms to get OR
    sparse_pauli_or = get_OR_btwn_sparse_paulis(qc, terms)
    # take product with accumulated terms in sparse_pauli_result to get AND for all timesteps
    return sparse_pauli_or.simplify()

def get_AND_btwn_timesteps(qc, agent_ix):
    timestep_terms = []
    for timestep in range(qc.num_timesteps-1): 
        timestep_sparse_pauli = get_OR_btwn_arcs(qc, agent_ix, timestep)
        timestep_terms.append(timestep_sparse_pauli)
    sparse_pauli_and_btwn_timesteps = get_AND_btwn_sparse_pauli_terms(qc, timestep_terms)
    return sparse_pauli_and_btwn_timesteps.simplify()
     
def get_AND_btwn_agents(qc, gamma):
    agent_sparse_pauli_terms = []
    for agent_ix in range(qc.num_agents): 
        agent_sparse_pauli = get_AND_btwn_timesteps(qc, agent_ix)
        agent_sparse_pauli_terms.append(agent_sparse_pauli)

    sparse_pauli_result = get_AND_btwn_sparse_pauli_terms(qc, agent_sparse_pauli_terms)
    return sparse_pauli_result.simplify()

def get_AND_btwn_sparse_pauli_terms(qc, sparse_pauli_terms):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for term in sparse_pauli_terms:
        sparse_pauli_result = sparse_pauli_result.compose(term)
    return sparse_pauli_result.simplify()


# In[84]:

def append_x_term(qc, q1, beta):
    qc.rx(beta, q1)
    return qc

def get_mixer_operator_circuit(qc, beta):
    # apply mixer only to solution qubits and ancilla qubits
    start = qc.num_input_qubits
    end = qc.num_qubits
    for n in range(start, end):
        qc = append_x_term(qc, n, beta)
    return qc


# In[85]:


def get_qaoa_circuit(G, beta, gamma):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    qc = reset_circuit(G)

    # set input_qubits
    # ==== reuse_input 
    #qc = set_input_qubits(qc, G)
    qc.barrier()

    # set ancillas
    start = qc.num_input_qubits + qc.num_soln_qubits
    end = start + qc.num_ancilla_qubits
    qc.reset(range(start, end))
    
    # TODO: determine whether Hadamards go on the input qubits or not
    # layer of hadamards to only the solution qubits and ancillas
    start = qc.num_input_qubits
    end = start +  qc.num_soln_qubits
    qc.h(range(start, end))
    qc.barrier()
    # second, apply p alternating operators
    for i in range(p):
        qc = get_cost_operator_circuit(qc, G, gamma[i])
        qc = get_mixer_operator_circuit(qc, beta[i])
        
    # Finally, do not forget to measure the solution qubits!
    qc.barrier(range(qc.num_qubits))
    start = qc.num_input_qubits
    end = qc.num_input_qubits + qc.num_soln_qubits
    qubits = range(start, end)
    classical_bits = range(qc.num_classical)
    for i,j in zip(qubits, classical_bits):
        qc.measure(i, j)
    return qc

# In[87]:


def invert_counts(counts):
    return {k[::-1]:v for k, v in counts.items()}


# In[88]:

def get_substring(qc, x, timestep, agent):
    num_encoding_bits = qc.num_encoding_bits
    num_timesteps = qc.num_timesteps
    start_ix = agent*num_timesteps*num_encoding_bits    
    end_ix = (agent + 1)*num_timesteps*num_encoding_bits    
    x_agent = x[start_ix:end_ix]
    x_timestep_agent_substring = x_agent[(timestep*num_encoding_bits):((timestep + 1)*num_encoding_bits)]
    return x_timestep_agent_substring
                

def check_adjacency(qc, G, x):
    num_timesteps = qc.num_timesteps
    num_agents = qc.num_agents
    for agent in range(num_agents):
        for timestep in range(num_timesteps-1):
            agent_timestep_flag = check_adjacency_agent_timestep(qc, G, x, timestep, agent)
            if not agent_timestep_flag:
                return False
    return True
            
            
def check_adjacency_agent_timestep(qc, G, x, timestep, agent):
    num_encoding_bits = qc.num_encoding_bits
    x_timestep_agent_substring_1 = get_substring(qc, x, timestep, agent)
    x_timestep_agent_substring_2 = get_substring(qc, x, timestep + 1, agent)
    
    i = get_AM_indices(x_timestep_agent_substring_1)
    j = get_AM_indices(x_timestep_agent_substring_2)
    
    AM_list = nx.adjacency_matrix(G)
    AM_arr = np.asarray(AM_list.todense())
    
    if AM_arr[i,j] == 1:    
        return True    
    else:
        return False
    
def get_AM_indices(x_timestep_agent_substring):
    return int(x_timestep_agent_substring, 2)


def boolean_obj_maep_0(qc, G, x):
    # if num_arcs = 1
    if x=='0001':
        return 0
    else:
        return 1
    # if num_arcs == 2
    #if any([x=='0001', x=='0010']):
    #    return 0
    #else:
    #    return 1
    adjacency_flag = check_adjacency(qc, G, x)
    # To check that all edges are visited:
    # for each pair of consecutive timesteps, i and i+1, check 
    # create a *set* (no dupes)
    # for each pair of (consecutive timestep , agent), check that there exists an entry in the directed adjacency matrix
    # if so: add that entry to the set
    # for all entries in the directed adjacency matrix, check that there's an element in the set
    # ===== start jm_hack
#   all_arcs_flag = check_arcs(x, G)
    all_arcs_flag = True
    # ===== end jm_hack
    if all([adjacency_flag, all_arcs_flag]):
        return 0
    else:
        return 1

# In[89]:


def compute_energy(qc, G, counts):
    energy = 0
    total_counts = 0
    for meas, meas_count in counts.items():
        obj_for_meas = boolean_obj_maep_0(qc, G, meas)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts

def get_black_box_objective(qc, G, p):
    backend = Aer.get_backend('aer_simulator_matrix_product_state')
    #backend.set_options(method='stabilizer')
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(G, beta, gamma)
        counts = execute(qc, backend, seed_simulator=7).result().get_counts()
        # return the energy.  notice we need to invert the counts before passing them to compute_energy
        return compute_energy(qc, G, invert_counts(counts))
    return f



