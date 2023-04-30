import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle
from results_analysis_demand_graph import *

from qiskit_optimization.algorithms import MinimumEigenOptimizer

# from qiskit_aer import Aer
from qiskit.algorithms.minimum_eigensolvers import QAOA
from qiskit.algorithms.optimizers import COBYLA
from qiskit.primitives import Sampler

from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from qiskit_optimization import QuadraticProgram



def add_create_quadratic_dict(qp, num_vertices, num_positions):
    qp.quadratic_dict={}
    for i in range(num_vertices):
        for p in range(num_positions):
            for i_2 in range(num_vertices):
                for p_2 in range(num_positions):
                    qp.quadratic_dict[("x_{}_{}".format(i,p), "x_{}_{}".format(i_2,p_2))]=0
    return qp
    

def get_origin_dest_variables(qp, subgraph_agent_j):
    origin = subgraph_agent_j.origin_destination_tuples[0][0]
    dest = subgraph_agent_j.origin_destination_tuples[0][1]
    num_positions = len(subgraph_agent_j.nodes)
    return 'x_'+str(origin)+'_0', 'x_'+str(dest)+'_'+str(num_positions-1)

def add_constraint_1(qp, subgraph_agent_j, penalty_1):            
    origin_str, dest_str = get_origin_dest_variables(qp, subgraph_agent_j)
    qp.quadratic_dict[(origin_str, origin_str)] = -1*penalty_1
    qp.quadratic_dict[(dest_str, dest_str)] = -1*penalty_1
    return qp

def add_constraint_1i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1i):            
    for i in range(num_vertices):
        for p in range(num_positions):
            x_i_p = "x_{}_{}".format(i,p)
            curr_entry = qp.quadratic_dict[(x_i_p, x_i_p)]
            qp.quadratic_dict[(x_i_p, x_i_p)]= curr_entry - 2*penalty_1i
    return qp

def add_constraint_1ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1ii):
    for i in range(num_vertices):
        for p in range(num_positions):
            for q in range(num_positions):
                x_i_p = "x_{}_{}".format(i,p)
                x_i_q = "x_{}_{}".format(i,q)
                curr_entry = qp.quadratic_dict[(x_i_p, x_i_q)]
                qp.quadratic_dict[(x_i_p, x_i_q)]= curr_entry + 1*penalty_1ii
    return qp

def add_constraint_2i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2i):
    # same as 1i
    qp = add_constraint_1i(qp, subgraph_agent_j, penalty_2i)
    return qp

def add_constraint_2ii(qp,  subgraph_agent_j, num_vertices, num_positions, penalty_2ii):
    for p in range(num_positions):
        for i in range(num_vertices):
            for j in range(num_vertices):
                x_i_p = "x_{}_{}".format(i,p)
                x_j_p = "x_{}_{}".format(j,p)
                curr_entry = qp.quadratic_dict[(x_i_p, x_j_p)]
                qp.quadratic_dict[(x_i_p, x_j_p)]= curr_entry + penalty_2ii
    return qp

def add_constraint_3(qp,  subgraph_agent_j, num_vertices, num_positions, penalty_3):
    for i in range(num_vertices):
        for p in range(num_positions):
            for q in range(num_positions):
                if p==q:
                    continue            
                else:
                    x_i_p = "x_{}_{}".format(i,p)
                    x_i_q = "x_{}_{}".format(i,q)
                    curr_entry = qp.quadratic_dict[(x_i_p, x_i_q)]
                    qp.quadratic_dict[(x_i_p, x_i_q)]= curr_entry + 1*penalty_3
    return qp


def add_obj_fn(qp,  subgraph_agent_j, num_vertices, num_positions):
    for p in range(num_positions-1):
        for i in range(num_vertices):
            for j in range(num_vertices):
                if i==j:
                    continue
                else:
                    x_i_p = "x_{}_{}".format(i,p)
                    x_j_next_p = "x_{}_{}".format(j,p+1)
                    curr_entry = qp.quadratic_dict[(x_i_p, x_j_next_p)]

                    try:
                        w_i_j = subgraph_agent_j.edges[(i,j)]['weight']
                    except:
                        import pdb
                        pdb.set_trace()
                    qp.quadratic_dict[(x_i_p, x_j_next_p)]= curr_entry + (w_i_j)
    return qp


def get_qp(subgraph_agent_j):
    qp = QuadraticProgram()

    # add binary variables to the problem (this doesn't return anything)
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    for i in range(num_vertices):
        for p in range(num_positions):
            qp.binary_var("x_{}_{}".format(i,p))
    return qp


def get_weight_dict():
    # hard-coded 
    edge_list = [(0,1),(1,2),(2,3),(3,0),(0,2),(2,0),(0,3),(1,3),(3,1),(3,2),(2,1),(1,0)]
    weight_list = [10,20,4,2,23,65,3,4,5,6,90,8]
    weight_dict={}
    for edge, weight in zip(edge_list, weight_list):
        weight_dict[edge] = {'weight': weight}
    return weight_dict
    

def add_weights(subgraph_agent_j, weight_dict):
    nx.set_edge_attributes(subgraph_agent_j, weight_dict)
    return subgraph_agent_j

def run_qaoa_vertex_based_agent_j(subgraph_agent_j, p, initial_path=None, maxiter=None, betas_gammas_init=None):
    # subgraph_agent_j must already have the edges, with weights added as attributes
    qp = get_qp(subgraph_agent_j)

    penalty_1i = 10
    penalty_1ii = 10
    penalty_2i = 10
    penalty_2ii = 10
    penalty_3 = 10

    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)

    qp = add_create_quadratic_dict(qp, num_vertices, num_positions)
    qp = add_constraint_1i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1i)
    qp = add_constraint_1ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1ii)
    qp = add_constraint_2i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2i)
    qp = add_constraint_2ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2ii)
    qp = add_obj_fn(qp, subgraph_agent_j, num_vertices, num_positions)

    qp.minimize(quadratic=qp.quadratic_dict)
    
    meo = MinimumEigenOptimizer(QAOA(sampler=Sampler(), optimizer=COBYLA(maxiter=maxiter), reps=p))
    result = meo.solve(qp)
    return result.min_eigen_solver_result.optimal_point 


