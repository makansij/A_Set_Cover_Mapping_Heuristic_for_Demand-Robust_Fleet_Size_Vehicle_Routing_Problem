#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import itertools
from itertools import chain, combinations
from dimod import BinaryQuadraticModel
from pyqubo import Array, Placeholder, Constraint

def generate_constraints(cqm_model):
    cqm_model = generate_constraint_cover_customers(cqm_model)
    cqm_model = generate_constraint_flow(cqm_model)
    return cqm_model

def generate_constraints(model):                                                                         
    model = generate_constraint_coverage(model)                                                          
    model = generate_constraint_flow(model)                                                              
    return model                                                                                         
                                                                                                         
def coverage_rule(model, j):                                                                             
    sum_list = []                                                                                        
    for i in range(model.num_customers+1):                                                               
        for s_ix in  range(model.num_time_values):                                                       
            for t_ix in  range(model.num_time_values):                                                   
                if is_fixed(model, i, s_ix, j, t_ix):                                                    
                    continue                                                                             
                else:                                                                                    
                    var_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)                        
                    exec_string='sum_list.append(model.'+var_string+')'                                  
                    exec(exec_string)                                                                    
    return pe.quicksum(sum_list) == 1                                                                    
                                                                                                         
def generate_constraint_coverage(model):                                                                 
    model.del_component('coverage_constraint')                                                           
    model.del_component('coverage_constraint_index')                                                     
    model.add_component('coverage_constraint', pe.Constraint(range(1, model.num_customers+1), rule = coverage_rule))
    return model

def get_LHS_sum(model, i, s_ix):
    sum_list = []
    for j in range(model.num_customers+1):
        for t_ix in range(model.num_time_values):
            if is_fixed(model, j, t_ix, i, s_ix):
                continue                    
            else:
                var_string='x_'+str(j)+'_'+str(t_ix)+'_'+str(i)+'_'+str(s_ix)
                exec_string='sum_list.append(model.'+var_string+')'
                exec(exec_string)                            
    return pe.quicksum(sum_list)
    
def get_RHS_sum(model, i, s_ix):           
    sum_list = []
    for j in range(1, model.num_customers+2):
        for t_ix in range(model.num_time_values):
            if is_fixed(model, i, s_ix, j, t_ix):
                continue
            else:
                var_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)
                exec_string='sum_list.append(model.'+var_string+')'
                exec(exec_string)
    return pe.quicksum(sum_list)
    
def flow_rule(model, i, s):
    LHS_sum= get_LHS_sum(model, i, s)
    RHS_sum= get_RHS_sum(model, i, s)
    try:
        if RHS_sum==0 and LHS_sum ==0:
            return pe.Constraint.Skip
        else:
            return LHS_sum == RHS_sum
    except:
        return LHS_sum == RHS_sum
    
def generate_constraint_flow(model):           
    model.del_component('flow_constraint')
    model.del_component('flow_constraint_index')    
    model.add_component('flow_constraint', pe.Constraint(range(1, model.num_customers+1), range(model.num_time_values), rule = flow_rule))
    return model

def get_b_j(m, i, j, s):
    e_j = m.time_table['e_i'].values[j]
    d_ij = m.distance_matrix[i,j]
    first_arg = e_j
    second_arg = s + d_ij
    return max(first_arg, second_arg)

def check_too_late(bqm_arc_based_model, i, s_ix, j, t_ix):
    m = bqm_arc_based_model
    s = m.time_values[s_ix]
    l_j = m.time_table['l_i'].values[j]
    b_j = get_b_j(m, i, j, s)
    if  b_j > l_j:
        return True
    else:
        return False

def check_time_consistent(m, i, s_ix, j, t_ix):
    s = m.time_values[s_ix]
    t = m.time_values[t_ix]
    s_j = m.time_table['s_i'].values[j]
    b_j = get_b_j(m, i, j, s)
    if  t < b_j + s_j:
        return True
    else:
        return False
   
def is_fixed(bqm_arc_based_model, i, s_ix, j, t_ix):
    # if method returns "True", then the variable should be set to 0
    check_no_enter_original = check_no_enter_original_depot(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_no_enter_original:
        return True

    check_no_leave_final_flag = check_no_leave_final_depot(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_no_leave_final_flag:
        return True

    check_leave_original_time_0_flag = check_leave_original_time_0(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_leave_original_time_0_flag:
        return True
 
    check_too_late_flag = check_too_late(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_too_late_flag:
        return True

    check_time_consistent_flag = check_time_consistent(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_time_consistent_flag:
        return True

    check_no_self_loop_flag = check_no_self_loop(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_no_self_loop_flag:
        return True

    check_no_leave_cust_at_time_0_flag = check_no_leave_cust_at_time_0(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_no_leave_cust_at_time_0_flag:
        return True

    check_no_leave_final_depot_time_0_flag = check_no_leave_final_depot_time_0(bqm_arc_based_model, i, s_ix, j, t_ix)
    if check_no_leave_final_depot_time_0_flag:
        return True

    return False

def check_no_enter_original_depot(bqm_arc_based_model, i, s_ix, j, t_ix): 
    if j==0:
        return True
    return False

def check_no_leave_final_depot(bqm_arc_based_model, i, s_ix, j, t_ix):
    N = bqm_arc_based_model.num_customers + 1
    if i==N:
        return True
    return False 

def check_leave_original_time_0(bqm_arc_based_model, i, s_ix, j, t_ix):
    if s_ix==0:
        return False
    elif i==0:
        return True 

def check_no_self_loop(bqm_arc_based_model, i, s_ix, j, t_ix):
    if i==j:
        return True
    return False 

def check_no_leave_cust_at_time_0(bqm_arc_based_model, i, s_ix, j, t_ix):
    if i==0:
        return False
    else:
        if s_ix==0:
            return True
        else:
            return False

def check_no_leave_final_depot_time_0(bqm_arc_based_model, i, s_ix, j, t_ix):
    if t_ix==0:
        return True
    else:
        return False


