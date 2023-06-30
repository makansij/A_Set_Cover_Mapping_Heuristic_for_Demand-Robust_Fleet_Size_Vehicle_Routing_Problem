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

#from qiskit_optimization.algorithms import MinimumEigenOptimizer
#from qiskit.algorithms.minimum_eigensolvers import QAOA

# from qiskit_aer import Aer
#from qiskit.algorithms.minimum_eigensolvers import QAOA
#from qiskit.algorithms.optimizers import COBYLA, NELDER_MEAD
#from qiskit.primitives import Sampler
#
#from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
#from qiskit import Aer, execute
#from qiskit.circuit import Parameter
#from qiskit.circuit.library.standard_gates import RXGate, SwapGate, XXPlusYYGate
#from qiskit_optimization import QuadraticProgram
import main_maep_demand_graph 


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
            for q in range(num_positions):
               x_i_p = get_bit_at_ix(subgraph_agent_j, bitstring, i, p)
               x_i_q = get_bit_at_ix(subgraph_agent_j, bitstring, i, q)
               running_sum = running_sum + x_i_p*x_i_q
    return running_sum

def constraint_2i(subgraph_agent_j, x):
    c_1i=constraint_1i(subgraph_agent_j, x)
    return c_1i

def constraint_2ii(subgraph_agent_j, x):
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    running_sum = 0 
    for i in range(num_vertices):
        for p in range(num_positions):
            x_i_p = get_bit_at_ix(subgraph_agent_j, bitstring, i,p)
            running_sum = running_sum + x_i_p
    return -2*running_sum

def is_feasible_vertex_based(qc, subgraph_agent_j, x):
  c1i = constraint_1i(qc, G, x)
  c1ii = constraint_1ii(qc, G, x)
  c2i = constraint_2i(qc, G, x)
  c2ii = constraint_2ii(qc, G, x)
  total=c1i + c1ii+ c2i +c2ii
  if total==0:
    return True
  return False


def add_create_quadratic_dict(qp, num_vertices, num_positions):
    qp.quadratic_dict={}
    for i in range(num_vertices):
        for p in range(num_positions):
            for i_2 in range(num_vertices):
                for p_2 in range(num_positions):
                    qp.quadratic_dict[("x_{}_{}".format(i, p), "x_{}_{}".format(i_2, p_2))]=0
    return qp

def add_create_linear_dict(qp, num_vertices, num_positions):
    qp.linear_dict={}
    for i in range(num_vertices):
        for p in range(num_positions):
                qp.linear_dict["x_{}_{}".format(i, p)] = 0
    return qp


def add_constraint_1i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1i):
    for i in range(num_vertices):
        for p in range(num_positions):
            x_i_p = "x_{}_{}".format(i,p)
            curr_entry = qp.linear_dict[x_i_p]                                               
            qp.linear_dict[x_i_p] = curr_entry - 2*penalty_1i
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

                    w_i_j = subgraph_agent_j.edges[(i,j)]['weight']
                    qp.quadratic_dict[(x_i_p, x_j_next_p)]= curr_entry + w_i_j
    return qp


def get_qp(subgraph_agent_j):
    qp = QuadraticProgram()

    # add binary variables to the problem (this doesn't return anything)
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    for i in range(num_vertices):
        for p in range(num_positions):
            qp.binary_var("x_{}_{}".format(i,p))

    penalty = subgraph_agent_j.penalty

    penalty_1i = penalty
    penalty_1ii = penalty
    penalty_2i = penalty
    penalty_2ii = penalty

    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)

    qp = add_create_quadratic_dict(qp, num_vertices, num_positions)
    qp = add_create_linear_dict(qp, num_vertices, num_positions)
    
    qp = add_constraint_1i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1i)
    qp = add_constraint_1ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1ii)
    qp = add_constraint_2i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2i)
    qp = add_constraint_2ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2ii)
    qp = add_obj_fn(qp, subgraph_agent_j, num_vertices, num_positions)

    qp.minimize(quadratic=qp.quadratic_dict, linear=qp.linear_dict, constant=2*num_positions*penalty)

    return qp

def get_qp_wo_objective(subgraph_agent_j):
    qp = QuadraticProgram()

    # add binary variables to the problem (this doesn't return anything)
    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)
    for i in range(num_vertices):
        for p in range(num_positions):
            qp.binary_var("x_{}_{}".format(i,p))

    penalty = subgraph_agent_j.penalty

    penalty_1i = penalty
    penalty_1ii = penalty
    penalty_2i = penalty
    penalty_2ii = penalty

    num_positions = len(subgraph_agent_j.nodes)
    num_vertices = len(subgraph_agent_j.nodes)

    qp = add_create_quadratic_dict(qp, num_vertices, num_positions)
    qp = add_create_linear_dict(qp, num_vertices, num_positions)
    
    qp = add_constraint_1i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1i)
    qp = add_constraint_1ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_1ii)
    qp = add_constraint_2i(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2i)
    qp = add_constraint_2ii(qp, subgraph_agent_j, num_vertices, num_positions, penalty_2ii)

    qp.minimize(quadratic=qp.quadratic_dict, linear=qp.linear_dict, constant=2*num_positions*penalty)

    return qp

def get_weight_dict(G_str):
    # These are mappings from edge to weight.
    # weights exist for all edges, but we only use entries in the dictionary corresponding to edges in the reduced graph subgraph_agent_j

    if G_str=='100_2000_20':
      weights_dict = main_maep_demand_graph.G_100_2000_20.weights_dict 
    if G_str=='200_2000_50_1_5_10_500':
      weights_dict = main_maep_demand_graph.G_200_2000_50_1_5_10_500.weights_dict 
    if G_str=='200_2000_50_1_5_40_50':
      weights_dict = main_maep_demand_graph.G_200_2000_50_1_5_40_50.weights_dict 
    if G_str=='200_2000_50_1_5_10_50':
      weights_dict = main_maep_demand_graph.G_200_2000_50_1_5_10_50.weights_dict 
    if G_str=='30_60_5_1_5_10_500':
      weights_dict = main_maep_demand_graph.G_30_60_5_1_5_10_500.weights_dict 
    if G_str=='30_60_5_1_5_40_50':
      weights_dict = main_maep_demand_graph.G_30_60_5_1_5_40_50.weights_dict 
    if G_str=='30_60_5_1_5_10_50':
      weights_dict = main_maep_demand_graph.G_30_60_5_1_5_10_50.weights_dict 
    if G_str=='100_2000_20_1_5_10_500':
      weights_dict = main_maep_demand_graph.G_100_2000_20_1_5_10_500.weights_dict 
    if G_str=='100_2000_20_1_5_40_50':
      weights_dict = main_maep_demand_graph.G_100_2000_20_1_5_40_50.weights_dict 
    if G_str=='100_2000_20_1_5_10_50':
      weights_dict = main_maep_demand_graph.G_100_2000_20_1_5_10_50.weights_dict 
    if G_str=='100_2000_20_new':
      weights_dict = main_maep_demand_graph.G_100_2000_20_new.weights_dict 
    if G_str=='200_2000_50':
      weights_dict = main_maep_demand_graph.G_200_2000_50.weights_dict 
    if G_str=='30_60_5':
      weights_dict = main_maep_demand_graph.G_30_60_5.weights_dict 
    if G_str=='30_60_5_new':
      weights_dict = main_maep_demand_graph.G_30_60_5_new.weights_dict 
    if G_str=='20_60_5':
      weights_dict = main_maep_demand_graph.G_20_60_5.weights_dict 
    if G_str=='realistic':
      weights_dict = main_maep_demand_graph.G_realistic.weights_dict 
    if G_str=='cycle':
      weights_dict = main_maep_demand_graph.G_cycle.weights_dict 
    if G_str=='32_16_1_non_homo':
      weights_dict = main_maep_demand_graph.G_32_16_1_non_homo.weights_dict 
    if G_str=='10_5_1_non_homo':
      weights_dict = main_maep_demand_graph.G_10_5_1_non_homo.weights_dict 
    if G_str=='4_2_1':
      weights_dict = main_maep_demand_graph.G_4_2_1.weights_dict 
    if G_str=='16_8_1_pairs':
      weights_dict = main_maep_demand_graph.G_16_8_1_pairs.weights_dict 
    if G_str=='16_8_1_non_homo':
      weights_dict = main_maep_demand_graph.G_16_8_1_non_homo.weights_dict 
    if G_str=='16_8_1':
      weights_dict = main_maep_demand_graph.G_16_8_1.weights_dict 
    if G_str=='8_4_1':
      weights_dict = main_maep_demand_graph.G_8_4_1.weights_dict 
    if G_str=='8_4_1_non_homo':
      weights_dict = main_maep_demand_graph.G_8_4_1_non_homo.weights_dict 
    if G_str=='8_4_2_non_homo':
      weights_dict = main_maep_demand_graph.G_8_4_2_non_homo.weights_dict 
    if G_str=='6_3_1':
      weights_dict = main_maep_demand_graph.G_6_3_1.weights_dict 
    if G_str=='imbalanced':
      weights_dict = main_maep_demand_graph.G_imbalanced.weights_dict 
    if G_str=='imbalanced_2':
      weights_dict = main_maep_demand_graph.G_imbalanced_2.weights_dict 
    if G_str=='imbalanced_3':
      weights_dict = main_maep_demand_graph.G_imbalanced_3.weights_dict 
    if G_str=='imbalanced_4':
      weights_dict = main_maep_demand_graph.G_imbalanced_4.weights_dict 
    if G_str=='21_17_3_1_3_3_5':
      weights_dict = main_maep_demand_graph.G_21_17_3_1_3_3_5.weights_dict 
    if G_str=='21_17_3_1_2_2_3':
      weights_dict = main_maep_demand_graph.G_21_17_3_1_2_2_3.weights_dict 
    return weights_dict


def add_weights(subgraph_agent_j, weights_dict):
    # for each combination of two ctgs_subgraphs/nodes in subgraph_agent_j, 
    # get start_end
    # get the weight for arc from  end1 to start2, update the weight dict: (node1,node2):
    # get the weight for arc from  end2 to start1
    weight_attr_dict={}
    combos = itertools.combinations(list(sorted(subgraph_agent_j.nodes)), 2)
    for ix, pair in enumerate(combos):
       node1 = pair[0]
       node2 = pair[1]
       start_end_1 = subgraph_agent_j.nodes[node1]['start_end']
       start_1 = start_end_1[0]
       end_1 = start_end_1[1]

       start_end_2 = subgraph_agent_j.nodes[node2]['start_end']
       start_2 = start_end_2[0]
       end_2 = start_end_2[1]

       if end_1==start_2:
         weight1 = 0  
       else:
         weight1 = weights_dict[(end_1, start_2)]  
       subgraph_agent_j_arc1=(node1, node2)
       weight_attr_dict[subgraph_agent_j_arc1] = {'weight': weight1}

       if end_2==start_1:
         weight2 = 0  
       else:
         weight2 = weights_dict[(end_2, start_1)]       
       subgraph_agent_j_arc2=(node2, node1)
       weight_attr_dict[subgraph_agent_j_arc2] = {'weight': weight2}

    nx.set_edge_attributes(subgraph_agent_j, weight_attr_dict)
    return subgraph_agent_j

def get_cost_operator(subgraph_agent_j):    
    qp = get_qp(subgraph_agent_j)

    return qp.to_ising()

def get_indices_for_v(G, v):
    start=v*G.k
    end=(v+1)*G.k
    return range(start, end)

def qc_get_initial_state(subgraph_agent_j):
    n = len(subgraph_agent_j.nodes)
    qc_initial = QuantumCircuit(n**2)
    initial_string = [int(x) for x in list(np.eye(n).flatten())]
    list_of_ixs = []
    for ix in range(len(initial_string)):
        if initial_string[ix] == 1:
            list_of_ixs.append(ix)
    qc_initial.x(list_of_ixs)
    qc_initial.barrier()

# one ring mixer for *each* position

def qc_get_mixer(subgraph_agent_j):
    n = len(subgraph_agent_j.nodes)
    qc = QuantumCircuit(n**2)
    subgraph_agent_j.k = len(subgraph_agent_j.nodes)
    beta = Parameter("beta")
    # apply ring mixer ceiling(n/2) times
    N = int(np.ceil(float(n)/2))
    for i in range(N):
        qc_ring = qc_get_ring_mixer(qc, subgraph_agent_j, beta)
    return qc

def qc_get_ring_mixer(qc, G, beta):
    '''
    4 qubits total:
    qubits 0 and 1 are for vertex 0
    qubits 2 and 3 are for vertex 1
    '''
    nodes = G.nodes
    for v in G.nodes:
        qc = qc_get_last_parity_mixer(qc, G, v, beta)
        qc = qc_get_even_parity_mixer(qc, G, v, beta)
        qc = qc_get_odd_parity_mixer(qc, G, v, beta)
    return qc

def qc_get_last_parity_mixer(qc, G, v, beta):

    indices_v = get_indices_for_v(G, v)
    if G.k < 4:
        return qc
    if G.k%2 == 0:
        xygate = XXPlusYYGate(beta)
        last = indices_v[-1]
        first = indices_v[0]
        qc.append(xygate, [first, last])
    else:
        sparse_evo = PauliEvolutionGate(SparsePauliOp('I'*G.k), time=beta)
        # apply only to the qudits for vertex v
        qc.append(sparse_evo, indices_v)
    return qc

def qc_get_even_parity_mixer(qc, G, v, beta):
    indices_v = get_indices_for_v(G, v)
    nodes = G.nodes
    xygate = XXPlusYYGate(beta)
    indices_to_use = indices_v[::2]
    # remove last index if k+1 doesn't exist
    if indices_to_use[-1]==indices_v[-1]:
        indices_to_use = indices_to_use[:-1]
    for k in indices_to_use:
        qc.append(xygate, [k, k+1])
    return qc

def qc_get_odd_parity_mixer(qc, G, v, beta):
    indices_v = get_indices_for_v(G, v)
    nodes = G.nodes
    xygate = XXPlusYYGate(beta)
    indices_to_use = indices_v[1::2]
    # remove last index if k+1 doesn't exist
    if indices_to_use[-1]==indices_v[-1]:
        indices_to_use = indices_to_use[:-1]
    for k in indices_to_use:
        qc.append(xygate, [k, k+1])
    return qc

def solve_dwave(subgraph_agent_j):
    import dimod
    import dwave_networkx 
    import networkx as nx
    from vrp_problem import VRPProblem
    from vrp_solution import VRPSolution
    from itertools import product
    import DWaveSolvers
    import networkx as nx
    import numpy as np
    from queue import Queue

    G = subgraph_agent_j
    #qubo_dict = dwave_networkx.traveling_salesperson_qubo(G)
    #qubo = Qubo()
    #qubo.dict = qubo_dict
    solver_type = 'qpu'
    #sample = DWaveSolvers.solve_qubo(qubo, solver_type = solver_type)
    # get the sampler
    sampler = DWaveSolvers.get_solver(solver_type)

    # solve and time it
    start=time.time()
    route=dwave_networkx.traveling_salesperson(G, sampler=sampler, start=None)
    end=time.time()
    elapsed_time = end-start
    return route, elapsed_time

def run_qaoa_vertex_based_agent_j(subgraph_agent_j, p, initial_path=None, maxiter=None, betas_gammas_init=None, relaxed=False, alpha=1.0, xy_mixer=False, dwave=False):
    # subgraph_agent_j must already have the edges, with weights added as attributes
    qp = get_qp(subgraph_agent_j)

    from qiskit import Aer
    from qiskit.primitives import BaseSampler, BackendSampler
    backend = Aer.get_backend('aer_simulator')

    if dwave:
        route = solve_dwave(subgraph_agent_j)
        return route

    if subgraph_agent_j.warm_start:
        ####
        n = len(subgraph_agent_j.nodes)
        qc = QuantumCircuit(n**2)
        initial_string = [int(x) for x in list(np.eye(n).flatten())]
        list_of_ixs=[]
        for ix in range(len(initial_string)):
            if initial_string[ix]==1:
                list_of_ixs.append(ix)
        initial_state=qc.x(list_of_ixs)
        ####
        qaoa = QAOA(sampler=BackendSampler(backend, options={'max_memory_mb':281474976710656}), optimizer=NELDER_MEAD(maxiter=maxiter), reps=p, initial_state=qc, aggregation=alpha)
        meo = MinimumEigenOptimizer(qaoa)
        result = meo.solve(qp)
        return result.min_eigen_solver_result.optimal_point 
    
    if relaxed:
        qaoa_mes = QAOA(sampler=BackendSampler(backend, options={'max_memory_mb':281474976710656}), optimizer=COBYLA(), aggregation=alpha)
        ws_qaoa = WarmStartQAOAOptimizer(pre_solver=CplexOptimizer(), relax_for_pre_solver=True, qaoa=qaoa_mes, epsilon=0.0)
        ws_result = ws_qaoa.solve(qp)
        return ws_result.min_eigen_solver_result.optimal_point 

    if xy_mixer:
        # get initial feasible state
        qc_initial = qc_get_initial_state(subgraph_agent_j)
        # get mixer
        qc_mixer = qc_get_mixer(subgraph_agent_j)

        qaoa = QAOA(sampler=Sampler(), optimizer=NELDER_MEAD(maxiter=maxiter), reps=p, mixer=qc_mixer, initial_state=qc_initial)
        meo = MinimumEigenOptimizer(qaoa)
        result = meo.solve(qp)
        return result.min_eigen_solver_result.optimal_point 
    else:
        qaoa = QAOA(sampler=BackendSampler(backend, options={'max_memory_mb':281474976710656}), optimizer=NELDER_MEAD(maxiter=maxiter), reps=p, aggregation=alpha)
        meo = MinimumEigenOptimizer(qaoa)
        result = meo.solve(qp)
        return result.min_eigen_solver_result.optimal_point 
      
 
