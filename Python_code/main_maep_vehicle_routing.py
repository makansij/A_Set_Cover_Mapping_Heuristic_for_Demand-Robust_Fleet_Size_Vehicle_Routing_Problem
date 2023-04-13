#!/usr/bin/env python
# coding: utf-8

# In[1]:

import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages') 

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
from QAOA_MAEP_0_vehicle_routing_wo_time import *
import os
from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter

import argparse


### Graphs
### graph 3_4_1
G_3_4_1 = nx.DiGraph()
G_3_4_1.add_nodes_from([0,1,2])
G_3_4_1.add_edges_from([(0,1),(1,2),(0,2),(2,0)])
G_3_4_1.origin_destination_tuples=[(0,2)]

### graph 4_6_1
# ### Set up graph
G_4_6_1 = nx.DiGraph()                                                 
G_4_6_1.add_nodes_from([0,1,2,3])                                    
G_4_6_1.add_edges_from([(0,1),(1,2),(2,3),(3,0),(0,2),(2,0)])        
G_4_6_1.origin_destination_tuples=[(0,3)]

### graph 4_6_2
G_4_6_2 = nx.DiGraph()                                                 
G_4_6_2.add_nodes_from([0,1,2,3])                                    
G_4_6_2.add_edges_from([(0,1),(1,2),(2,3),(3,0),(0,2),(2,0)])        
G_4_6_2.origin_destination_tuples=[(0,3),(0,3)]


if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 main_maep_vehicle_routing.py  --graph 3_4_1 --warm_start --penalty 10 --p 1'
    parser = argparse.ArgumentParser(description='run maep vehicle routing.')
    parser.add_argument('--graph', type=str, default='', help='which graph? ')
    parser.add_argument('--warm_start', action=argparse.BooleanOptionalAction)
    parser.add_argument('--penalty', type=int, default=1, help='penalty ')
    parser.add_argument('--p', type=int, default=1, help=' circuit depth ')
    parser.add_argument('--grid', action=argparse.BooleanOptionalAction)
   
    args = parser.parse_args()
    warm_start = args.warm_start
    penalty = args.penalty
    graph = args.graph
    p = args.p
    grid = args.grid
    
    if graph=='3_4_1':
      G = G_3_4_1
    if graph=='4_6_1':
      G = G_4_6_1
    if graph=='4_6_2':
      G = G_4_6_2
    
    
    # Add attributes to G
    G.warm_start = warm_start
    G.penalty = penalty
    G.p = p
    
    network_name=str(len(G.nodes))+'_'+str(len(G.edges))+'_'+str(len(G.origin_destination_tuples))
    directory = 'vehicle_routing_'+network_name+'/'
    
    ##### Create directory if doesn't exist
    if not os.path.isdir(directory):
        os.mkdir(directory)
    
    if grid:
        # run_qaoa using a grid of starting points, and record the expectation and success prob for each one
        grid = get_grid(p)
        energies = np.empty((3,3))
        probabilities = np.empty((3,3))
        for betas_gammas_init in grid:
             
            res_sample = run_qaoa(G, p, betas_gammas_init=betas_gammas_init)
            maxiter = 60*p
            
            # pickle the res_sample
            file_name = directory+'betas_gammas_init_p='+str(p)+'_maxiter='+str(maxiter)+'_'+network_name+'_warm_start='+str(G.warm_start)+'_penalty='+str(G.penalty)+'.pickle'
            with open(file_name, 'wb') as file_:
                cloudpickle.dump(betas_gammas_init, file_)
            
            print('get expectation for the grid point')
            counts = get_counts(G, res_sample, p)
            energy = compute_energy(qc, G, counts)
            with open(directory+'expectation_p='+str(p)+'_'+network_name+'.pickle', 'wb') as file_:
                cloudpickle.dump(energy, file_)
            energies.append(energy)

            print('get probability of optimal solution for the grid point (same as success prob)')
            prob_optimal = get_prob_optimal_soln(qc, G, counts)
            with open(directory+'success_prob_p='+str(p)+'_'+network_name+'.pickle', 'wb') as file_:
                cloudpickle.dump(prob_optimal, file_)
            probabilities.append(prob_optimal)
  
    else: 
        # run_qaoa   
        res_sample = run_qaoa(G, p)
        maxiter = 60*p
        
        # pickle the res_sample
        with open(directory+'maep_0_vehicle_routing_res_sample_p='+str(p)+'_maxiter='+str(maxiter)+'_'+network_name+'_warm_start='+str(G.warm_start)+'_penalty='+str(G.penalty)+'.pickle', 'wb') as file_:
            cloudpickle.dump(res_sample, file_)
        
        print('get the histogram of the counts')
        counts = get_counts(G, res_sample, p)
        qc=qc_circuit_vehicle_routing(G)
        x, y = get_histogram(qc, G, counts, p, boolean_obj_vehicle_routing)
        with open(directory+'x_y_p='+str(p)+'_'+network_name+'.pickle', 'wb') as file_:
            cloudpickle.dump(zip(x,y), file_)
    



