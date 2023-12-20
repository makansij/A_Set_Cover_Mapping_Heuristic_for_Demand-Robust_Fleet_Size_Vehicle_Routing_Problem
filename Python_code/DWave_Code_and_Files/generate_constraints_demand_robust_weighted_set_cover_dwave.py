#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import itertools
from itertools import chain, combinations

def generate_constraints(cqm_model):
    # Set constraints, similar to Pyomo/PyRos
    for a_ix in range(cqm_model.num_scenarios):
        for elm in list(cqm_model.U):
            A_curr = cqm_model.A[a_ix]
            if elm not in A_curr:
                continue
            coverage_label=f"coverage_constraint_{a_ix}_{elm}"
            try:
                cqm_model.add_constraint(coverage_rule(cqm_model, a_ix, elm), label=coverage_label)
            except:
                cqm_model.remove_constraint(label=coverage_label)
                cqm_model.add_constraint(coverage_rule(cqm_model, a_ix, elm), label=coverage_label)
                
    for a_ix in range(1, cqm_model.num_scenarios+1):
        coverage_label=f"robust_constraint_{a_ix}"
        try:
            cqm_model.add_constraint(robust_rule(cqm_model, a_ix), label=coverage_label)
        except:
            cqm_model.remove_constraint(label=coverage_label)
            cqm_model.add_constraint(robust_rule(cqm_model, a_ix), label=coverage_label)
    return cqm_model

def coverage_rule(cqm_model, a_ix, elm):
    sum_first_stage = get_sum_first_stage(cqm_model, elm)
    sum_second_stage = get_sum_second_stage(cqm_model, elm, a_ix)
    return sum_first_stage + sum_second_stage >= 1

def get_sum_first_stage(cqm_model, elm):
    sum_list = []
    for s in range(cqm_model.num_sets):
        S = cqm_model.S[s]
        if elm in S:
            var_string = 'x_0_'+str(s)
            exec_string='sum_list.append(cqm_model.'+var_string+')'
            exec(exec_string)
    return sum(sum_list)
    
def get_sum_second_stage(cqm_model, elm, a_ix):
    sum_list = []
    for s in range(cqm_model.num_sets):
        S = cqm_model.S[s]
        if elm in S:
            # need to increase by 1 because indices for scenarios start at 1.  0 is for first stage.
            var_string = 'x_'+str(a_ix + 1)+'_'+str(s)
            exec_string='sum_list.append(cqm_model.'+var_string+')'
            exec(exec_string)
    return sum(sum_list)

def robust_rule(cqm_model, a_ix):
    sum_list = []
    for s in range(cqm_model.num_sets):
        var_string_sigma = 'sigma'
        var_string_c_0 = 'c_0_'+str(s)
        var_string_x_0 = 'x_0_'+str(s)
        var_string_x_A = 'x_'+str(a_ix)+'_'+str(s)
        exec_string='sum_list.append(cqm_model.' + var_string_c_0 +'*(cqm_model.' + var_string_x_0 + '+'+'cqm_model.'+var_string_sigma+'*cqm_model.'+var_string_x_A+'))'
        print(exec_string)
        exec(exec_string)
    return sum(sum_list) - cqm_model.z <= 0

