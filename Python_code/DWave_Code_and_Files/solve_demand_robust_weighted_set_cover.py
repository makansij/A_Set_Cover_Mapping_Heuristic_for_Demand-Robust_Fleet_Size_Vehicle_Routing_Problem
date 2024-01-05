#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time

from dwave.system import LeapHybridCQMSampler

import pyomo
import pyomo.environ as pe
import numpy as np
import generate_constraints_demand_robust_weighted_set_cover as gen_constr
import generate_objective_demand_robust_weighted_set_cover as gen_obj
import generate_constraints_demand_robust_weighted_set_cover_dwave as gen_constr_dwave
import generate_objective_demand_robust_weighted_set_cover_dwave as gen_obj_dwave

class Result:
    def __init__(time, objective_val, data)
      self.time = time
      self.objective_val = objective_val
      self.data = data

def solve_demand_robust_weighted_set_cover(model, dwave=False):
    if dwave:
        start_time = time.time()
        model = gen_constr_dwave.generate_constraints(model)
        end_time = time.time()
        print('finished generating constraints for demand_robust_weighted_set_cover for solving using dwave, time was ', end_time - start_time)
        start_time = time.time()
        model = gen_obj_dwave.generate_objective(model)
        end_time = time.time()
        print('finished adding objective for demand_robust_weighted_set_cover for solving using dwave, time was ', end_time - start_time)
        #import pdb
        #pdb.set_trace()
        sampler = LeapHybridCQMSampler()
        start_time = time.time()
        sampleset = sampler.sample_cqm(model)                    
        feasible_sampleset = sampleset.filter(lambda row: row.is_feasible)   
        print("Number of feasible solutions: {}.  Number of samples: {}.".format(len(feasible_sampleset), len(sampleset)))
        results = feasible_sampleset.first.sample
        end_time = time.time()
        print('finished solving drwsc using dwave, time was ', end_time - start_time)
    else:
        start_time = time.time()
        model = gen_constr.generate_constraints(model)
        end_time = time.time()
        print('finished generating constraints for demand_robust_weighted_set_cover, time was ', end_time - start_time)
        start_time = time.time()
        model = gen_obj.generate_objective(model)
        end_time = time.time()
        print('finished adding objective for demand_robust_weighted_set_cover, time was ', end_time - start_time)
        start_time = time.time()
        solver = pyomo.opt.SolverFactory('gurobi')
        results = solver.solve(model)
        end_time = time.time()
        print('finished solving drwsc using gurobi, time was ', end_time - start_time)
    return results
   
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
            

