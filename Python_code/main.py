#!/usr/bin/env python
# coding: utf-8

import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle

from qaoa_maep_0 import get_counts, run_qaoa, get_histogram, compute_energy, get_qaoa_circuit, compute_inner_product, success_probability, get_optimal_solution_dicts_3_3, get_success_prob


G = nx.Graph()
G.add_nodes_from([0, 1, 2])                                                       
G.add_edges_from([(0, 1), (1, 2), (0,2), (2, 1)])                                 
G.m = 1

directory = 'H_1_H_2/'

N = 5
p_values = [100, 20, 10, 5, 1]
#N = 2
#p_values = [5, 1]
A_p_values = []
A_p_success_values = []
for p in p_values:
    Success_prob_p = []
    Expected_values_p = []
    Variance_values_p = []
    for i in range(N):
        print('run QAOA potentially with different random seed')
        res_sample = run_qaoa(G, p)
        print('get the histogram of the counts')
        counts = get_counts(G, res_sample, p)
        x,y = get_histogram(G, counts, p)
        with open(directory+"x_y_p="+str(p)+"_i="+str(i)+"_original.pickle", "wb") as file_:
            cloudpickle.dump(zip(x,y), file_)


        print('compute expected value of the histogram')
        E_p = compute_energy(counts, G)
        Expected_values_p.append(E_p)
        
        # get success probability using the parameters found previously
        # FIX THIS
        optimal_solution_dict = get_optimal_solution_dicts_3_3()
        success_prob = get_success_prob(G, res_sample, optimal_solution_dict, p)
        # save success probability
        with open(directory+"success_prob_p="+str(p)+"_i="+str(i)+".pickle", "wb") as file_:
            cloudpickle.dump(success_prob, file_)
        Success_prob_p += [success_prob]

#         print('compute variance of the histogram')
#         E_p = compute_energy(counts, G)
#         Variance_values_p.append(V_p)

    # get Expected value data point
    print('compute average of the expected values for p='+str(p))
    A_p = np.mean(Expected_values_p)
    print('A_p=average for p='+str(p))
    print('plot the data point: (A_p, p)')
    A_p_values.append(A_p)

    with open(directory+"A_p="+str(p)+"_original.pickle", "wb") as file_:
        cloudpickle.dump((A_p_values), file_)

    # compute average success probability
    Average_success_prob = np.mean(Success_prob_p)
    A_p_success_values.append(Average_success_prob)
    with open(directory+"A_success_prob_values_p="+str(p)+".pickle", "wb") as file_:
        cloudpickle.dump((Average_success_prob), file_)

#     # get Variance data point
#     print('compute average of the variances values for p='+str(p))
#     print('V_p= average of variances for p='+str(p))
#     print('plot the data point: (V_p, p)')
       
