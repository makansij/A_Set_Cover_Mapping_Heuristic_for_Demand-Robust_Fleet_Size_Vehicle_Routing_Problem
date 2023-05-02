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
import main_maep_demand_graph 

global G_4_2_1
global G_3_4_1
global G_4_6_1
global G_4_6_2


def get_ix_i_p(subgraph_agent_j, i,p):
    num_pos = len(subgraph_agent_j.nodes)
    return i*(num_pos - 1) + p

def get_bit_at_ix(subgraph_agent_j, bitstring, i,p):
    ix = get_ix_i_p(subgraph_agent_j, i,p)
    return str(bitstring[ix])

def constraint_1i(subgraph_agent_j, x):
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    running_sum = 0 
    for i in range(num_vertices):
        for p in range(num_positions):
            x_i_p = get_bit_at_ix(subgraph_agent_j, x, i,p)
            if x_i_p=='1':
                print(i,p)
            running_sum = running_sum + int(x_i_p)
    return -2*running_sum

def constraint_1ii(subgraph_agent_j, x):
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    running_sum = 0 
    for i in range(num_vertices):
        for p in range(num_positions):
            x_i_p = get_bit_at_ix(subgraph_agent_j, bitstring, i,p)
            running_sum = running_sum + x_i_p
    return -2*running_sum

def vertex_based_obj(qc, subgraph_agent_j, x):
  origin_dest=G.origin_destination_tuples[0]
  origin=origin_dest[0]
  dest=origin_dest[1]
  #c1 = constraint_1i(qc, G, x)
  #c1 = constraint_1ii(qc, G, x)
  #c1 = constraint_2i(qc, G, x)
  #c1 = constraint_2ii(qc, G, x)
  qp = add_constraint_1i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1i)
  qp = add_constraint_1ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1ii)
  qp = add_constraint_2i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2i)
  qp = add_constraint_2ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2ii)
  H3vii = H3vii_obj(qc, G, x)
  cost = 0 
  return cost + G.penalty*(H3vii) #H1 + H3i + H3ii+ H3iii+ H3iv+ H3v+ H3vi+ H3vii)
  #return cost + G.penalty*(H1 + H3i+ H3ii+ H3iii + H3iv+ H3v+ H3vi+ H3vii)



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
    qp = add_constraint_1i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2i)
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
                        # get the start and end for each subtrail
                        # get the *end* of node i
                        # get the *start* of node j
                        start_end_i = subgraph_agent_j.nodes[i]['start_end']
                        start_end_j = subgraph_agent_j.nodes[j]['start_end']
                        start = start_end_i[1]
                        end = start_end_j[0]
                        w_i_j = subgraph_agent_j.edges[(start,end)]['weight']
                        #w_i_j = subgraph_agent_j.edges[(i,j)]['weight']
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

def get_weight_dict(G_str):
    # These are mappings from edge to weight.
    # weights exist for all edges, and we only use entries in the dictionary corresponding to edges in the reduced graph subgraph_agent_j

    if G_str=='4_2_1':
      weights_dict = main_maep_demand_graph.G_4_2_1.weights_dict 
    return weights_dict

#    weight_dict={}
#    for edge, weight in weights_dict.items():
#        weight_dict[edge] = {'weight': weight}
#    return weight_dict
    

def add_weights(subgraph_agent_j, weight_dict):
    # for each combination of two ctgs_subgraphs/nodes in subgraph_agent_j, 
    # get start_end
    # get the weight for arc from  end1 to start2, update the weight dict: (node1,node2):
    # get the weight for arc from  end2 to start1
    import pdb
    pdb.set_trace()
    weight_attr_dict={}
    combos = combinations(list(subgraph_agent_j.nodes), 2)
    for ix, pair in enumerate(combos):
       node1 = pair[0]
       node2 = pair[1]
       start_end_1 = subgraph_agent_j.nodes[node1]['start_end']
       start_1 = start_end_1[0]
       end_1 = start_end_1[1]

       start_end_2 = subgraph_agent_j.nodes[node2]['start_end']
       start_2 = start_end_2[0]
       end_2 = start_end_2[1]

       weight1 = weights_dict[(end_1, start_2)]       
       subgraph_agent_j_arc1=(node1, node2)
       weight_attr_dict[subgraph_agent_j_arc1] = {'weight': weight1}

       weight2 = weights_dict[(end_2, start_1)]       
       subgraph_agent_j_arc2=(node2, node1)
       weight_attr_dict[subgraph_agent_j_arc2] = {'weight': weight2}

    nx.set_edge_attributes(subgraph_agent_j, weight_attr_dict)
    return subgraph_agent_j

def get_cost_operator(subgraph_agent_j):    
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

    return qp.to_ising()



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



