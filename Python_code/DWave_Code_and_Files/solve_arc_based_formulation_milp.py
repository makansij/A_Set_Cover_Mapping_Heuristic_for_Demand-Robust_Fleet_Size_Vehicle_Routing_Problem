#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time
import dimod

from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np

import utils 
import generate_constraints_arc_based_milp as gen_constr
import generate_objective_arc_based_milp as gen_obj


def solve_arc_based(time_table, distance_matrix):
    print('setting up the pyomo milp model')
    start_time = time.time()
    model = utils.setup_model_arc_based_milp(time_table, distance_matrix)
    model = gen_constr.generate_constraints(model)
    model = gen_obj.generate_objective(model)
    end_time = time.time()
    print('finished setting up arc_based pyomo model, time was ', end_time - start_time)
    setup_time = end_time-start_time
    
    start_time = time.time() 
    print('solving')
    solver= pe.SolverFactory('gurobi')
    results = solver.solve(model)
    end_time = time.time()
    solve_time = end_time - start_time

    elapsed_time = setup_time + solve_time 
    print('the total time from setup to solve was ', elapsed_time)
    # Remember there is some lazy evaluation in the sampleset, so it doesn't actually run until you request a sample
    objective_val = model.objective_fn_expression.expr()
    print('objective is ', objective_val)
    result = (elapsed_time, objective_val, results)

    return model, result

