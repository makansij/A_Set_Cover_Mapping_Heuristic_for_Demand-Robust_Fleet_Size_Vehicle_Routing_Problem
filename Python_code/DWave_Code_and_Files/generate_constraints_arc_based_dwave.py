#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import itertools
from itertools import chain, combinations

def generate_constraints(bqm_model):
    bqm_model = generate_constraint_cover_customers(bqm_model)
    bqm_model = generate_constraint_flow(bqm_model)
    bqm_model = generate_constraint_no_enter_original_depot_rule(bqm_model)
    bqm_model = generate_constraint_no_leave_final_depot_rule(bqm_model)
    bqm_model = generate_constraint_leave_original_depot_time_0(bqm_model)
    bqm_model = generate_constraint_too_late(bqm_model)
    bqm_model = generate_constraint_time_consistent(bqm_model)
    bqm_model = generate_constraint_no_self_loop(bqm_model)
   
 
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

def get_cover_customers_dict(bqm, j):
    cover_customers_dict = {}
    # We do NOT include the final depot in this summation, hence sum up to m.num_customers+1
    for i in range(bqm_model.num_customers + 1):
        for t_ix in range(bqm_model.num_time_values):
            for s_ix in range(bqm_model.num_time_values):
                 bqm_model.cover_customers_dict
    return cover_customers_dict
 
def generate_constraint_cover_customers(bqm):
    for j in range(1,bqm_model.num_customers+1):
        coverage_dict = get_coverage_dict()
    m.del_component('constraint_cover_customers')
    m.del_component('constraint_cover_customers_index')
    m.add_component('constraint_cover_customers', pe.Constraint(range(1, m.num_customers+1), rule = cover_customers_rule))
    return m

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
        exec(exec_string)
    return sum(sum_list) - cqm_model.z <= 0

