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


# ### Set up graph
# - Graph has 4 vertices, 6 arcs
# - see picture in "vertex-based-encoding"

# In[53]:


G = nx.DiGraph()
G.add_nodes_from([0,1,2,3])
G.add_edges_from([(0,1),(1,2),(2,3),(3,0),(0,2),(2,0)])
nx.draw(G, with_labels=True, alpha=0.8, node_size=500)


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
                indices_list = compute_indices(counter, i, j, bitstring_i, bitstring_j, num_encoding_bits)
                input_list_indices = input_list_indices + indices_list
                counter += 1
    return input_list_indices
                                
def set_input_qubits(qc, G):
    # for each entry in adjacency matrix:
    #        get start and end vertices
    #        create bitstring encoding
    
    # set all input qubits to 0
    qc.reset(range(qc.num_input_qubits))
    
    input_list_indices = get_input_list(G)
#     # ==== jm_hack
    input_list_indices = list(filter(lambda x: x<8, input_list_indices))
#     # ==== end jm_hack
    qc.x(input_list_indices)
    return qc
    


# In[56]:


def reset_circuit(G):
    # Input qubits
    num_vertices = len(G.nodes)
    # number of timesteps corresponds to number of solution qubits that we compare with input qubits
    num_timesteps = 1
    # TODO:  set = number of edges, for now, just 2 arcs
    num_arcs = 2 #len(G.edges)
    num_encoding_bits = int(np.round(np.log2(num_vertices)))
    # number of nonzero entries in AM = number of arcs
    num_input_qubits = num_arcs*2*num_encoding_bits

    # solution qubits
    num_agents = 1
    num_soln_qubits = num_timesteps*2*num_encoding_bits

    # ancilla qubits
    # TODO: Can we reuse ancillas?
    num_ancilla_qubits = num_arcs*2*num_encoding_bits

    # set up circuit
    num_qubits = num_input_qubits + num_soln_qubits + num_ancilla_qubits
    num_classical = num_soln_qubits
    qc = QuantumCircuit(num_qubits, num_classical)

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
    qc.ccx(q1, q2, result_bit)
    qc.x(result_bit)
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
    # if odd number of bits, Rz gate gamma is same sign (because Rz gate introduces negative automatically)
    # if even number of bits, Rz gate gamma is negative
    num_bits = len(bits)
    if num_bits%2==0:
        constant_factor= -1*constant_factor
    if num_bits==0:
        return qc
    elif num_bits==1:
        qc.rz(2*constant_factor, bits[-1])
        return qc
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


def get_and_terms(qc, qubits):
    arg_len = len(qubits)
    terms = []
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    for ix in qubits:
        pauli_string = pauli_string_I[:ix]+'Z' + pauli_string_I[(ix + 1):]
        sparse_pauli_Z = SparsePauliOp([pauli_string], np.array([1]))
        sparse_pauli_term = sparse_pauli_I - sparse_pauli_Z
        sparse_pauli_result = sparse_pauli_result.compose(sparse_pauli_term)
    constant = 1/(2**arg_len)
    sparse_pauli_result = constant*sparse_pauli_result    
    return sparse_pauli_result

def get_or_terms(qc, sparse_paulis):
    # generate Hamiltonian for the OR between functions represented by  the sparse Paulis in the list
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
    return sparse_pauli_result

def get_qubits(qc, arc_ix):
    num_encoding_bits = qc.num_encoding_bits
    return [qc.num_input_qubits + qc.num_soln_qubits + i for i in range(2*num_encoding_bits)]

def qc_combine_AND_and_OR(qc, gamma):
    total_num_qubits = qc.num_qubits
    pauli_string_I = 'I'*total_num_qubits
    sparse_pauli_I = SparsePauliOp([pauli_string_I], np.array([1]))
    sparse_pauli_result = SparsePauliOp([pauli_string_I], np.array([1]))
    
    for timestep in range(qc.num_timesteps):
        # AND for each arc
        terms = []
        for arc_ix in range(qc.num_arcs):
            qubits_arc_ix = get_qubits(qc, arc_ix)
            term = get_and_terms(qc, qubits_arc_ix)
            terms.append(term)
        # take product of terms to get OR
        sparse_pauli_or = get_or_terms(qc, terms)
        # take product with accumulated terms in sparse_pauli_result to get AND for all timesteps
        sparse_pauli_result = sparse_pauli_result.compose(sparse_pauli_or)

    sparse_evo = PauliEvolutionGate(sparse_pauli_result, time=gamma)
    qc.append(sparse_evo, range(qc.num_qubits))    
    qc.barrier()
    return qc

# ### Cost Operator

# In[82]:


# "with" => bitwise operation
# "btwn" => aggregate operation

def qc_XNOR_with_AM_entry(qc, gamma):
    # use quantum equivalent of classical logic for AND between input qubits and solution qubits
    # TODO: we would do this for all vertices
    #  for i in range(qc.num_vertices):
    # for each timestep, compare 2*num_encoding_bits for pair of vertices for timesteps i and i+1
    # for each timestep, we compare with all the arcs
    # for each arc, we compare 2*num_encoding_bits
    num_encoding_bits=qc.num_encoding_bits
    # number of qubits between q1 and q2 is number of input qubits
    for timestep in range(qc.num_timesteps):
        for arc_ix in range(qc.num_arcs):
            for bit in range(2*num_encoding_bits):
                start_ix = 2*num_encoding_bits*arc_ix
                q1 = start_ix + bit
                q2 = timestep*2*num_encoding_bits + qc.num_input_qubits + bit
                result_bit = qc.num_input_qubits + qc.num_soln_qubits + start_ix + bit
                qc = bitwise_xnor(qc, q1, q2, result_bit)
            qc.barrier()
    return qc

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

def get_cost_operator_circuit(qc, gamma):
    qc = qc_XNOR_with_AM_entry(qc, gamma)
    qc = qc_combine_AND_and_OR(qc, gamma)
    # TODO: do the OR between timesteps
    #      qc_OR_btwn_timesteps(qc, gamma)
    return qc


# In[83]:


# qc = reset_circuit(G)
# qc =set_input_qubits(qc, G)
# qc = get_cost_operator_circuit(qc, 1)
# qc.draw()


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


def get_qaoa_circuit(beta, gamma):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    qc = reset_circuit(G)

    # set input_qubits
    qc = set_input_qubits(qc, G)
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
        qc = get_cost_operator_circuit(qc, gamma[i])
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


def boolean_obj(x):
    # 3 things we need to check in the solution bitstring: 1) adjacency 2) 
    # TODO:  don't hardcode the boolean objective.  Just check for adjacency, etc.
    # notice that we only measure qubits 2 and 3, so there are only 2 qubits as input
    if all([x[0]=='0', x[1]=='0', x[2]=='0', x[3]=='1']): 
        return 0
    else:
        return 1

boolean_obj('0001')


# In[89]:


def compute_energy(counts):
    energy = 0
    total_counts = 0
    for meas, meas_count in counts.items():
        obj_for_meas = boolean_obj(meas)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts


# In[ ]:

#qc = get_qaoa_circuit([np.pi/3], [np.pi/2])
#backend = Aer.get_backend('qasm_simulator')
## job = execute(qc, backend)
#job = execute(qc, backend, shots=1000)
#result = job.result()
#
## pickle the result
#with open('maep_0.pickle', 'wb') as file_:
#    cloudpickle.dump(result, file_)
#


# In[ ]:


def get_black_box_objective(p):
    backend = Aer.get_backend('qasm_simulator')
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(beta, gamma)
        counts = execute(qc, backend, seed_simulator=7).result().get_counts()
        # return the energy.  notice we need to invert the counts before passing them to compute_energy
        return compute_energy(invert_counts(counts))
    return f


## In[ ]:
#
#
# p is the number of QAOA alternating operators
p = 5
obj = get_black_box_objective(p)
init_point = np.array([0.81069872, 2.2067517, 0.83830696, 2.15579759, 0.37060699, 2.42068091, 6.1575306, 2.2453419, 3.85060091, 6.137845])

# We are going to limit the number of iterations to 2500
# res_sample = minimize(obj, init_point, method='COBYLA', options={'maxiter':2500, 'disp': True})
res_sample = minimize(obj, init_point, method='Nelder-Mead', options={'maxiter':2500, 'disp': True})
# pickle the result
with open('maep_0_res_sample.pickle', 'wb') as file_:
    cloudpickle.dump(res_sample, file_)


# In[ ]:


optimal_theta = res_sample['x']
qc = get_qaoa_circuit(optimal_theta[:p], optimal_theta[p:])
counts = invert_counts(execute(qc, backend).result().get_counts())
with open('maep_0_counts.pickle', 'wb') as file_:
    cloudpickle.dump(counts, file_)

#

