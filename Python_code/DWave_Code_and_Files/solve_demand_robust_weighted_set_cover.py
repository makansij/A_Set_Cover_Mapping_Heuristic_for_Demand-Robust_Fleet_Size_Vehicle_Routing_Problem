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
    model = generate_obj.generate_objective(model)
    print('finished adding objective for demand_robust_weighted_set_cover')
    solver = pyomo.opt.SolverFactory('glpk')
    results = solver.solve(model)
    return results
    
