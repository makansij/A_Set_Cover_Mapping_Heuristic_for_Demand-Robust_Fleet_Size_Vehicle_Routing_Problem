#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time

from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np

import utils 
import generate_constraints_arc_based_dwave_pruned as gen_constr
import generate_objective_arc_based_dwave_pruned as gen_obj


def solve_arc_based(time_table, distance_matrix, dwave=False):
    if dwave:
        print('setting up the model')
        start_time = time.time()
        bqm_arc_based_model = utils.setup_model_arc_based_dwave(time_table, distance_matrix)
        print('The dimension of the x variable is ', bqm_arc_based_model.x.shape)
        print('generating constraints and objective')
        H_constr = gen_constr.generate_constraints(bqm_arc_based_model)
        H_obj = gen_obj.generate_objective(bqm_arc_based_model)

        # Construct hamiltonian
        A = Placeholder("A")
        H = H_obj + A*H_constr
        print('compiling into a qubo model')
        qubo_model = H.compile()
        # Get bqm
        feed_dict = {'A': 4.0}
        print('converting to bqm')
        bqm_model = qubo_model.to_bqm(feed_dict=feed_dict)

        # Ken from DWave forum says that HybridCQMSampler will handle the Lagrange parameters, etc.
        sampler = LeapHybridSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')
        #sampler = LeapHybridCQMSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')
        sampleset = sampler.sample(bqm_model)
        end_time = time.time()
        elapsed_time = end_time - start_time
        print('finished solving arc_based using dwave, time was ', end_time - start_time)

        ## interpret the solution
        #samples_dict = list(sampleset.data())[0].sample
        #for i in range(bqm_arc_based_model.num_customers + 2):
        #    for s_ix in range(bqm_arc_based_model.num_time_values):
        #        for j in range(bqm_arc_based_model.num_customers + 2):
        #            for t_ix in range(bqm_arc_based_model.num_time_values):
        #                var_string='c'+'['+str(i)+']'+'['+str(s_ix)+']'+'['+str(j)+']'+'['+str(t_ix)+']'
        #                try:
        #                    if samples_dict[var_string]==1:
        #                        print('variable ', var_string, 'the value is ', samples_dict[var_string])
        #                except:
        #                    pass
        #                    # print('failed to find ', var_string)
        # check Number of violated constraints
        model = qubo_model
        print(' the number of variables is ', len(model.variables))
        decoded_samples = model.decode_sampleset(sampleset, feed_dict=feed_dict)
        best_sample = min(decoded_samples, key=lambda x: x.energy)
        broken_constr_dict = best_sample.constraints(only_broken=True)
        objective_val = len(list(filter(lambda x: 'objective' in x, broken_constr_dict.keys())))
        num_violated = len(list(filter(lambda x: 'objective' not in x, broken_constr_dict.keys())))
        print("number of routes is ", objective_val)
        print("number of violated constraints is ", num_violated)

        result = (elapsed_time, objective_val, broken_constr_dict)

    else:
        print('not implemented yet')
    return bqm_model, result
   
def convert_to_S_sets(route_set_instances_agent_type_dict):
    S_sets_tuples = []
    agent_types = route_set_instances_agent_type_dict.keys()
    for agent_type in agent_types:
        for route_set_instance in route_set_instances_agent_type_dict[agent_type]:
            S_sets_tuples.extend([(route_set_instance.S_t_l, route_set_instance)])
    return S_sets_tuples

def powerset(iterable):
    "powerset([1,2,3]) --> () (1,) (2,) (3,) (1,2) (1,3) (2,3) (1,2,3)"
    s = list(iterable)
    return itertools.chain.from_iterable(itertools.combinations(s, r) for r in range(len(s)+1))

def check_all_elements_covered_scenario(s_C_tuples, model):
    S_sets = [s_C_tuple[1] for s_C_tuple in s_C_tuples]
    infeasible_flag = False
    all_elements_in_C = functools.reduce(lambda x,y: x+y, S_sets)
    for k in range(model.num_scenarios):
        for elm in model.A[k]:
            if elm not in all_elements_in_C:
                infeasible_flag = True
                break
    return infeasible_flag

def compute_first_stage_cost(first_stage, model):
    set_indices = [s_C_tuple[0] for s_C_tuple in first_stage]
    return sum([model.c_0[s].value for s in set_indices])

def compute_second_stage_cost(first_stage, second_stage, model, k):
    m = utils.setup_model_weighted_set_cover(first_stage, second_stage, model, k)
    solver = pyomo.opt.SolverFactory('gurobi')
    results = solver.solve(m)
    
    # extract results from the model and compute cost
    S_set_indices = [atuple[0] for atuple in second_stage] 
    second_stage_set_indices_chosen = []
    for s in range(m.num_sets):
        if m.x[s].value == 1.0:
            original_model_s_index = S_set_indices[s]
            try:
              second_stage_set_indices_chosen.append(original_model_s_index)
            except:
              import pdb
              pdb.set_trace()
    objective_val = m.objective_fn_expression.expr()
    
    return second_stage_set_indices_chosen, objective_val

def brute_force_evaluation(model):
    solutions_dict = {}
    # order and numbering of the sets is consistent with the original model
    for s_C_tuples in powerset([(s,model.S[s].value) for s in range(model.num_sets)]):
        S_sets = [s_C_tuple[1] for s_C_tuple in s_C_tuples]
        if len(s_C_tuples) == 0:
            continue
        infeasible_flag = check_all_elements_covered_scenario(s_C_tuples, model)
        if infeasible_flag:
            print('set ', S_sets, ' is infeasible ')
            continue
        else:
            print('set ', S_sets, ' contains elements that can cover all scenarios')
            for perm in itertools.permutations(s_C_tuples, len(s_C_tuples)):
                for ix in range(1, len(perm)):
                    first_stage = perm[:ix]
                    second_stage = perm[ix:]
                    if first_stage == ((1, [3, 5]), (2, [4, 5])):
                        import pdb
                        pdb.set_trace()
                    first_stage_indices = [s_C_tuple[0] for s_C_tuple in first_stage]
                    first_stage_cost = compute_first_stage_cost(first_stage, model)
                    print(first_stage_cost)
                    first_stage_dict = {}
                    for k in range(model.num_scenarios):
                        # Purchase ONLY the MINIMUM-COST sets that you need to cover the scenario. 
                        # (Basically solve weighted set cover problem, where the universe is the 
                        # ...remaining elements for scenario k not covered by first stage decisions)
                        second_stage_sets_chosen, second_stage_cost = compute_second_stage_cost(first_stage, second_stage, model, k)
                        total_cost =  first_stage_cost + second_stage_cost
                        first_stage_dict[k] = (second_stage_sets_chosen, total_cost)
                    solutions_dict[tuple(first_stage_indices)] = first_stage_dict

    return solutions_dict
            

