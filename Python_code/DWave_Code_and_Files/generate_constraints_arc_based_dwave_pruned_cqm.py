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

def generate_constraint_cover_customers(cqm_model):
    # We do NOT include the final depot in this summation, hence sum up to m.num_customers+1
    for j in range(1, cqm_model.num_customers+1):
        cover_customers_label = 'cover_customers_'+str(j)
        try:
            cqm_model.add_constraint(cover_customers(cqm_model, j), label=cover_customers_label)
        except:
            cqm_model.remove_constraint(label=cover_customers_label)
            cqm_model.add_constraint(cover_customers(cqm_model, j), label=cover_customers_label)
    return cqm_model

def cover_customers(cqm_model, j):
    sum_list = []
    for i in range(cqm_model.num_customers+1):
        for s_ix in  range(cqm_model.num_time_values):
            for t_ix in  range(cqm_model.num_time_values):
                if is_fixed(cqm_model, i, s_ix, j, t_ix):
                    continue
                else:
                    var_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)
                    exec_string='sum_list.append(cqm_model.'+var_string+')'
                    exec(exec_string)
    return sum(sum_list)==1 

def get_LHS_sum(cqm_model, i, s_ix):
    sum_list = []
    for j in range(cqm_model.num_customers+1):
        for t_ix in range(cqm_model.num_time_values): 
            if is_fixed(cqm_model, j, t_ix, i, s_ix):
                continue
            else:
                var_string='x_'+str(j)+'_'+str(t_ix)+'_'+str(i)+'_'+str(s_ix)
                exec_string='sum_list.append(cqm_model.'+var_string+')'
                exec(exec_string)
    return sum(sum_list)

def get_RHS_sum(cqm_model, i, s_ix):
    sum_list = []
    for j in range(1, cqm_model.num_customers+2):
        for t_ix in range(cqm_model.num_time_values): 
            if is_fixed(cqm_model, i, s_ix, j, t_ix):
                continue
            else:
                var_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)
                exec_string='sum_list.append(cqm_model.'+var_string+')'
                exec(exec_string)
    return sum(sum_list)

def flow_constr_i_s_ix(cqm_model, i, s_ix):
    #LHS_sum= sum(bqm_arc_based_model.x[j, t_ix, i, s_ix] for j in range(bqm_arc_based_model.num_customers+1) for t_ix in range(bqm_arc_based_model.num_time_values) if not is_fixed(bqm_arc_based_model, j, t_ix, i, s_ix))
    LHS_sum= get_LHS_sum(cqm_model, i, s_ix)
    RHS_sum= get_RHS_sum(cqm_model, i, s_ix)
#    RHS_sum= sum(bqm_arc_based_model.x[i, s_ix, j, t_ix] for j in range(1, bqm_arc_based_model.num_customers+2) for t_ix in range(bqm_arc_based_model.num_time_values) if not is_fixed(bqm_arc_based_model, i, s_ix, j, t_ix))
    return LHS_sum - RHS_sum ==0
   
def generate_constraint_flow(cqm_model):
    for i in range(1, cqm_model.num_customers+1):
        for s_ix in  range(cqm_model.num_time_values):
            single_term = flow_constr_i_s_ix(cqm_model, i, s_ix)
            if single_term==True:
                continue
            if single_term==False:
                raise ValueError('something wrong. the constraint should not be False - that indicates infeasibility')
            flow_label = 'constr_flow_i='+str(i)+'_s_ix='+str(s_ix)
            try:
                cqm_model.add_constraint(single_term, label=flow_label)
            except:
                cqm_model.remove_constraint(label=flow_label)
                cqm_model.add_constraint(single_term, label=flow_label)
    return cqm_model

def no_enter_original_depot_constr(bqm_arc_based_model, i, s_ix, t_ix):
    return bqm_arc_based_model.x[i, s_ix, 0, t_ix]
   
def generate_constraint_no_enter_original_depot(bqm_arc_based_model):
    constr_no_enter_original_depot = 0.0
    for i in range(bqm_arc_based_model.num_customers+2):
        for s_ix in  range(bqm_arc_based_model.num_time_values):
            for t_ix in  range(bqm_arc_based_model.num_time_values):
                single_term = no_enter_original_depot_constr(bqm_arc_based_model, i, s_ix, t_ix)
                single_constraint = Constraint(single_term, label="constr_no_enter_original_i={}_s_ix={}_t_ix={}".format(i, s_ix, t_ix))
                constr_no_enter_original_depot += single_constraint
    return constr_no_enter_original_depot

def no_leave_final_depot_constr(bqm_arc_based_model, j, s_ix, t_ix):
    N = bqm_arc_based_model.num_customers + 1
    return bqm_arc_based_model.x[N, s_ix, j, t_ix] 
   
def generate_constraint_no_leave_final_depot(bqm_arc_based_model):
    constr_no_leave_final_depot = 0.0
    for j in range(bqm_arc_based_model.num_customers+2):
        for s_ix in  range(bqm_arc_based_model.num_time_values):
            for t_ix in  range(bqm_arc_based_model.num_time_values):
                single_term = no_leave_final_depot_constr(bqm_arc_based_model, j, s_ix, t_ix)
                single_constraint = Constraint(single_term, label="constr_no_leave_final_j={}_s_ix={}_t_ix={}".format(j, s_ix, t_ix))
                constr_no_leave_final_depot += single_constraint
    return constr_no_leave_final_depot

def leave_original_time_0_constr(bqm_arc_based_model, j, s_ix, t_ix):
    return Constraint(bqm_arc_based_model.x[0, s_ix, j, t_ix], label="constr_no_leave_final_j={}_s_ix={}_t_ix={}".format(j, s_ix, t_ix))
   
def generate_constraint_leave_original_time_0(bqm_arc_based_model):
    constr_leave_original_time_0 = 0.0
    for j in range(bqm_arc_based_model.num_customers+2):
        for t_ix in  range(bqm_arc_based_model.num_time_values):
            for s_ix in  range(bqm_arc_based_model.num_time_values):
                if s_ix==0:
                    continue
                single_term = leave_original_time_0_constr(bqm_arc_based_model, j, s_ix, t_ix)
                single_constraint = Constraint(single_term, label="constr_leave_original_time_0_j={}_s_ix={}_t_ix={}".format(j, s_ix, t_ix))
                constr_leave_original_time_0 += single_constraint
    return constr_leave_original_time_0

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

def generate_constraint_too_late(bqm_arc_based_model):
    constr_too_late = 0.0
    for i in range(bqm_arc_based_model.num_customers+2):
        for s_ix in  range(bqm_arc_based_model.num_time_values):
            for j in range(bqm_arc_based_model.num_customers+2):
                for t_ix in  range(bqm_arc_based_model.num_time_values):
                    infeasible = check_too_late(bqm_arc_based_model,i,s_ix,j,t_ix)
                    if infeasible:
                        single_term = bqm_arc_based_model.x[i, s_ix, j, t_ix]
                        single_constraint = Constraint(single_term, label="constr_too_late_i={}_s_ix={}_j={}_t_ix={}".format(i, s_ix, j, t_ix))
                        constr_too_late += single_constraint
    return constr_too_late

def check_time_consistent(m, i, s_ix, j, t_ix):
    s = m.time_values[s_ix]
    t = m.time_values[t_ix]
    s_j = m.time_table['s_i'].values[j]
    b_j = get_b_j(m, i, j, s)
    if  t < b_j + s_j:
        return True
    else:
        return False
   
def generate_constraint_time_consistent(bqm_arc_based_model):
    constr_time_consistent = 0.0
    for i in range(bqm_arc_based_model.num_customers+2):
        for s_ix in range(bqm_arc_based_model.num_time_values):
            for j in range(bqm_arc_based_model.num_customers+2):
                for t_ix in range(bqm_arc_based_model.num_time_values):
                    infeasible = check_time_consistent(bqm_arc_based_model,i,s_ix,j,t_ix)
                    if infeasible:
                        single_term = bqm_arc_based_model.x[i, s_ix, j, t_ix]
                        single_constraint = Constraint(single_term, label="constr_time_consistent_i={}_s_ix={}_j={}_t_ix={}".format(i, s_ix, j, t_ix))
                        constr_time_consistent += single_constraint
    return constr_time_consistent
  
def generate_constraint_no_self_loop(bqm_arc_based_model):
    constr_no_self_loop = 0.0
    for i in range(bqm_arc_based_model.num_customers+2):
        for s_ix in range(bqm_arc_based_model.num_time_values):
            for t_ix in range(bqm_arc_based_model.num_time_values):
                single_term = bqm_arc_based_model.x[i, s_ix, i, t_ix]
                single_constraint = Constraint(single_term, label="constr_no_self_loop_i={}_s_ix={}_t_ix={}".format(i, s_ix, t_ix))
                constr_no_self_loop += single_constraint
    return constr_no_self_loop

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


