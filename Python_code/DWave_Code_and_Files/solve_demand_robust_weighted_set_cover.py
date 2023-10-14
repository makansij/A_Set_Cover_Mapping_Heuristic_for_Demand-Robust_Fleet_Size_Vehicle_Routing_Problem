#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import generate_constraints_demand_robust_weighted_set_cover as gen_constr
import generate_objective_demand_robust_weighted_set_cover as gen_obj

def solve_demand_robust_weighted_set_cover(model):
    model = gen_constr.generate_constraints(model)
    print('finished generating constraints for demand_robust_weighted_set_cover')
    model = gen_obj.generate_objective(model)
    print('finished adding objective for demand_robust_weighted_set_cover')
    solver = pyomo.opt.SolverFactory('glpk')
    results = solver.solve(model)
    return results
   
def convert_to_S_sets(route_set_instances_agent_type_dict):
    S_sets = []
    for agent_type in agent_types:
        for route_set_instance in route_set_instances_agent_type_dict[agent_type]:
            S_sets.append(route_set_instance.S_t_l)
    return S_sets

# def  brute_force_evaluation


