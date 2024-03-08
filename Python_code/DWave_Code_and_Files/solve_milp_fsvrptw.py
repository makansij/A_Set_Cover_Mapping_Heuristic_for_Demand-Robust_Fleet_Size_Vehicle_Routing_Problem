#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time

from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from dwave.samplers import SimulatedAnnealingSampler
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np

import utils 
import generate_constraints_milp_fsvrptw as gen_constr
import generate_objective_milp_fsvrptw as gen_obj


def solve_milp_fsvrptw(time_table, distance_matrix, dwave=False, sampler=None, penalty=4.0):
    m = utils.setup_fsvrptw(time_table, distance_matrix)
    m = gen_constr.generate_constraints(m)
    m = gen_obj.generate_objective(m)
    solver = pyomo.opt.SolverFactory('gurobi')
    results = solver.solve(m)

    result = (elapsed_time, objective_val, broken_constr_dict, num_violated)
    return m, result
   

