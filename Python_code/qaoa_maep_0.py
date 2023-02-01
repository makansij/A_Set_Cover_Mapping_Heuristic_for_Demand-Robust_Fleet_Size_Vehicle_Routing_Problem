#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages')

import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
import itertools
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle


backend = Aer.get_backend('qasm_simulator')


def append_zz_term(qc, G,  q1, q2, gamma, constant_factor):
    n = G.number_of_edges()
    m = G.m
    qc.cx(q1, q2)
    qc.rz(2*gamma*constant_factor, q2)
    qc.cx(q1, q2)

def append_z_term(qc, G, q1, gamma, constant_factor):
    n = G.number_of_edges()
    m = G.m
    qc.rz(2*gamma*constant_factor, q1)

def get_cost_operator_circuit_H_1(G, gamma):
    n = G.number_of_edges()
    m = G.m
    qc = QuantumCircuit(m*n**2, m*n**2)
    for r_1 in range(m*n**2):
        for r_2 in range(m*n**2):
            if r_2 >= r_1:
                break
            append_zz_term(qc, G,  r_1, r_2, gamma, 1/2)
    for r in range(m*n**2):
        append_z_term(qc, G, r, gamma, (1-((m*n)/2)))
    return qc

def get_cost_operator_circuit_H_2(G, gamma):
    n = G.number_of_edges()
    m = G.m
    qc = QuantumCircuit(m*n**2, m*n**2)
    for r_1 in range(m*n**2):
        for r_2 in range(m*n**2):
            if r_2 >= r_1:
                break
            append_zz_term(qc, G,  r_1, r_2, gamma, 1/2)
    for r in range(m*n**2):
        append_z_term(qc, G, r, gamma, ((1-n)/2))
    return qc

def get_cost_operator_circuit_H_3(G, gamma):
    n = G.number_of_edges()
    m = G.m
    qc = QuantumCircuit(m*n**2, m*n**2)
    for j in range(m):
        for i in range(n-1):
            for k in range(n):
              r = comput_r()
              append_z_term(qc, G, r, gamma, 1/2)
    return qc

def get_cost_operator_circuit_H_2_boolean_fn(G, gamma):
    n = G.number_of_edges()
    m = G.m
    qc = QuantumCircuit(m*n**2, m*n**2)
    
    # H2 circuit
    i_j_tuples= itertools.product(range(G.m),range(n))
    for i_j in i_j_tuples:
        # for each "i,j", we construct an n-way "XOR"
        j = i_j[0]
        i = i_j[1]
        r_i_j = n*m*i + n*j
        append_n_way_xor_term(qc, G, r_i_j, gamma)
        qc.barrier()
    return qc

def append_n_way_xor_term(qc, G, r_i_j, gamma):
    # r_i_j is the starting index for the group of "n" bit
    # n=3, so we compute 3-way XOR between: q1, q2, and q3
    # last one (n=3) is where the result goes, and then this becomes input for the next term
    n = G.number_of_edges()
    # get all n indices for
    bit_indices = []
    for i in range(n):
        bit_indices = bit_indices + [r_i_j + i]
    # prepend a cx gate for all combinations of the bits, with n=3 as the target
    # since MaxCut tutorial overwrites the last bit, we'll do the same
    for i in range(n-1):
        ix_1 = bit_indices[i]
        ix_n = bit_indices[n-1]
        qc.cx(ix_1, ix_n)

    # place the Rz gate in the middle
    ix_n = bit_indices[n-1]
    qc.rz(2*gamma*(1/4), ix_n)
    
    # append the CNOT gate, so iterate through indices in reverse order
    for i in range(n-2,-1,-1):  # <----- CHECK THIS 
        ix_1 = bit_indices[i]
        ix_n = bit_indices[n-1]
        qc.cx(ix_1, ix_n)

    
def H_1_constant_term(G):
    n = G.number_of_edges()
    m = G.m
    constant = (n - m*(n**2) + (1/4)*(m**2)*(n**3) + (1/4)*m*(n**2))
    return constant

def H_2_constant_term(G):
    n = G.number_of_edges()
    m = G.m
    constant = ((1/4)*(n**3)*m - (1/4)*(n**2)*m)
    return constant

def append_x_term(qc, q1, beta):
    qc.rx(2*beta, q1)

def get_mixer_operator_circuit(G, beta):
    n = G.number_of_edges()
    m = G.m
    qc = QuantumCircuit(m*n**2, m*n**2)
    for r in range(m*n**2):
        append_x_term(qc, r, beta)
    return qc

def get_qaoa_circuit(G, beta, gamma, state_vector_flag=False):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    n = G.number_of_edges()
    m = G.m
    qc = QuantumCircuit(m*n**2, m*n**2)
    # first, apply a layer of Hadamards
    qc.h(range(m*n**2)) 
    # second, apply p alternating operators
    for i in range(p):
        qc += get_cost_operator_circuit_H_1(G,gamma[i])
        qc += get_cost_operator_circuit_H_2(G,gamma[i])
        qc += get_mixer_operator_circuit(G,beta[i])
    if not state_vector_flag:
      # finally, do not forget to measure the result!
      qc.barrier(range(m*n**2))
      qc.measure(range(m*n**2), range(m*n**2))
    return qc


def invert_counts(counts):
    return {k[::-1]:v for k, v in counts.items()}

# Here is where we would multiply by -1 if maximizing, like as is done for MaxCut
def H_original(x, G): 
    return H_1_original(x, G) + H_2_original(x, G)  - (H_1_constant_term(G) + H_2_constant_term(G)) # + H_3_original(x, G)

def H_1_original(x, G): 
    n = G.number_of_edges()
    m = G.m 
    sum_k = 0 
    for k in range(n):
        sum_i_j = 0 
        for i in range(n):
            for j in range(m):
                r = (n*m*i + n*j + k)
                sum_i_j += int(x[r])
        sum_k = sum_k + (1 - sum_i_j)**2
    return sum_k

def H_2_original(x, G): 
    n = G.number_of_edges()
    m = G.m 
    sum_i_j = 0 
    for i in range(n):
        for j in range(m):
            sum_k = 0 
            for k in range(n):
                r = (n*m*i + n*j + k)
                sum_k += int(x[r])
            sum_i_j = sum_i_j + (sum_k - 1)*sum_k
    return sum_i_j

def get_y(G):
    # The convention for order of edges is same as G.edges
    y =''
    for edge_1 in G.edges:
        for edge_2 in G.edges:
            if edge_1==edge_2:
                y+='1'
            elif any([edge_1[0] in edge_2, edge_1[1] in edge_2]):
                y+='1'
            else:
                y+='0'
    return y            

def get_y_and_x_bar(x):
    # first n**2 bits are y
    n = G.number_of_edges()
    m = G.m
    y = get_y(G)
    x_bar = x
    return y, x_bar

def H_3_original(x, G): 
    y, x_bar = get_y_and_x_bar(x, G)
    n = G.number_of_edges()
    m = G.m 
    result = 0 
    for j in range(m):
        for i in range(n-1):
            for k in range(n):
                r_1 = (n*m*i + n*j + k)
                if int(x_bar[r_1])==0:
                    continue
                if int(x_bar[r_1])==1:
                    l_1=k
                r_2 = (n*m*(i + 1) + n*j + k)
                if int(x_bar[r_2])==0:
                    continue
                if int(x_bar[r_2])==1:
                    l_2 = k
            y_l_1_l_2 = y[n*l_1 + l_2] 
            result += (1 - y_l_1_l_2)
    return result

def H_1_bar_objective(x, G):
    n = G.number_of_edges()
    m = G.m
    part_1 = 0
    for k in range(n):
        sum_i = 0
        for i in range(n):
            r = (n*i + k)
            x_r_int = int(x[r])
            sum_i += (-1)**x_r_int
        part_1 = part_1 + sum_i
        
    part_2 = 0
    for k in range(n):
        for i_1 in range(n):
            for i_2 in range(n):
                if i_1 < i_2:
                    r_1 = (n*i_1 + k)
                    r_2 = (n*i_2 + k)
                    x_r_1_int = int(x[r_1])
                    x_r_2_int = int(x[r_2])
                    part_2 = part_2 + ((-1)**x_r_1_int)*((-1)**x_r_2_int)

    return (1-(n/2))*part_1 + (1/4)*part_2


def is_feasible(x, G):
    # Check if solution bitstring "x" is feasible (traverses all the edges).  Notice it can be more than once
    n = G.number_of_edges()
    m = G.m
    result=True
    for k in range(n):
        # compute sum(x_(i,k)).  If =/= 1, then we missed a segment, or we served one segment twice.
        sum_k = 0
        for i in range(n):
            r = (n*i + k)
            sum_k += int(x[r])
        if sum_k != 1:
            if sum_k > 1:
                print('we visited segment k = ', k, str(int(sum_k))+ ' times ')
            if sum_k < 1:
                print('we do not visit segment k = ', k, ' at all')
            result = False
    return result


def display_bitstring(x, G):
    n = G.number_of_edges()
    m = G.m
    display_string=''
    for i,bit in enumerate(x):
        display_string+=str(bit)
        if (i+1)%n==0:
            display_string+=' '
    return display_string


def compute_energy(counts, G):
    energy = 0
    total_counts = 0
    for meas, meas_count in counts.items():
        obj_for_meas = H_original(meas, G)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts


def get_black_box_objective(G,p):
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(G, beta, gamma)
        counts = execute(qc, backend).result().get_counts()
        # counts = execute(qc, backend, seed_simulator=10).result().get_counts()
        # return the energy
        return compute_energy(invert_counts(counts), G)
    return f

def run_qaoa(G, p):
    # p is the number of QAOA alternating operators
    obj = get_black_box_objective(G, p)
    betas_gammas_p = matlib.repmat([0.81069872, 2.2067517], 1, p)
    res_sample = minimize(obj, betas_gammas_p, method='Nelder-Mead', options={'maxiter':2500, 'disp': True})
    return res_sample


def get_counts(G, res_sample, p):
    optimal_theta = res_sample['x']
    qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:])
    counts = invert_counts(execute(qc, backend).result().get_counts())
    return  counts


def get_histogram(G, counts, p):
    # optimal value = 0, and here H1 is the original objective.
    energies = defaultdict(int)
    for k, v in counts.items():
        energies[H_1_original(k, G)] += v
  
    with open("energies_p="+str(p)+'_original.pickle', "wb") as file_:
        cloudpickle.dump((energies), file_)
      
    x,y = zip(*energies.items())
    return x,y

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


# Endianness conversion tools from https://github.com/Qiskit/qiskit-terra/issues/1148#issuecomment-438574708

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
    for dict in optimal_solution_dicts:
      inner_product = compute_inner_product(state_vec, dict)
      success_prob += inner_product**2
    return success_prob

def get_success_prob(G, res_sample, optimal_solution_dicts, p):
    optimal_theta=res_sample['x']
    backend = Aer.get_backend('statevector_simulator')
    qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:], state_vector_flag=True)
    sv = get_adjusted_state(execute(qc, backend).result().get_statevector())
    state_vec = state_to_ampl_counts(sv)
    success_prob = success_probability(state_vec, optimal_solution_dicts)
    return success_prob

def get_optimal_solution_dicts_3_3():
    # TODO: make this more general so that it is not hardcoded
    optimal_solution_dict1={'100010001':1}
    optimal_solution_dict2={'010001100':1}
    optimal_solution_dict3={'001100010':1}
    return optimal_solution_dict1, optimal_solution_dict2, optimal_solution_dict3


