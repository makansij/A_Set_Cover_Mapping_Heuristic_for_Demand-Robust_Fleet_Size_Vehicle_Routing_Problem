#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages')

import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle


backend = Aer.get_backend('qasm_simulator')


def append_zz_term(qc, G, q1, q2, gamma):
    n = G.number_of_edges()
    qc.cx(q1, q2)
    qc.rz(2*gamma*2, q2)
    qc.cx(q1,q2)  

def append_z_term(qc, G, q1, gamma):
    n = G.number_of_edges()
    qc.rz(2*gamma*(2*(2-n)), q1)

def get_cost_operator_circuit(G, gamma):
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2, n**2)
    for r_1 in range(n**2):
        for r_2 in range(n**2):
            if r_2 >= r_1:
                break
            append_zz_term(qc, G,  r_1, r_2, gamma)
    for r in range(n**2):
        append_z_term(qc, G, r, gamma)
    return qc
    

def append_x_term(qc, q1, beta):
    qc.rx(2*beta, q1)

def get_mixer_operator_circuit(G, beta):
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2, n**2)
    for r in range(n**2):
        append_x_term(qc, r, beta)
    return qc



def get_qaoa_circuit(G, beta, gamma):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2, n**2)
    # first, apply a layer of Hadamards
    qc.h(range(n**2)) 
    # second, apply p alternating operators
    for i in range(p):
        qc += get_cost_operator_circuit(G,gamma[i])
        qc += get_mixer_operator_circuit(G,beta[i])
    # finally, do not forget to measure the result!
    qc.barrier(range(n**2))
    qc.measure(range(n**2), range(n**2))
    return qc


def invert_counts(counts):
    return {k[::-1]:v for k, v in counts.items()}

def H_1_original(x, G):
    n = G.number_of_edges()
    sum_k = 0
    for k in range(n):
        # compute sum(x_(i,k)).  If =/= 1, then we missed a segment, or we served one segment twice.
        sum_i = 0
        for i in range(n):
            r = (n*i + k)
            sum_i += int(x[r])
        sum_k = sum_k + (1-sum_i)**2
    return sum_k



# Here is where we would multiply by -1 if maximizing, like as is done for MaxCut
def H_1_bar_objective(x, G):
    n = G.number_of_edges()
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

def H_1_bar_objective_2(x, G):
    n = G.number_of_edges()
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
            
    return 2*(2-n)*part_1 + 2*part_2


def is_feasible(x, G):
    # Check if solution bitstring "x" is feasible (traverses all the edges).  Notice it can be more than once
    n = G.number_of_edges()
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
        obj_for_meas = H_1_bar_objective_2(meas, G)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts




def get_black_box_objective(G,p):
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(G, beta, gamma)
        #counts = execute(qc, backend).result().get_counts()
        counts = execute(qc, backend, seed_simulator=9).result().get_counts()
        # return the energy
        return compute_energy(invert_counts(counts), G)
    return f

def run_qaoa(G, p):
 
    # p is the number of QAOA alternating operators
    obj = get_black_box_objective(G, p)

    betas_gammas_p = matlib.repmat([0.81069872, 2.2067517], 1, p)
    res_sample = minimize(obj, betas_gammas_p, method='Nelder-Mead', options={'maxiter':500, 'disp': True})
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
        energies[H_1_bar_objective_2(k, G)] += v
  
    with open("energies_p="+str(p)+'.pickle', "wb") as file_:
        cloudpickle.dump((energies), file_)
      
    x,y = zip(*energies.items())
    return x,y

def get_median(counts, G):
    obj_fn_values=[]
    for k, v in counts.items():
        obj_fn_values.append(H_1_bar_objective_2(k,G))
    return np.median(obj_fn_values)
