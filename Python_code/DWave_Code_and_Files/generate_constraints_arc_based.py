#!/usr/bin/env python
# coding: utf-8

# shouldn't need this anymore now that we use virtual environments
#import sys
#sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import itertools
from itertools import chain, combinations

def generate_constraints(model):
    model = generate_constraint_cover_customers(model)
    model = generate_constraint_flow(model)
    model = generate_constraint_no_enter_original_depot_rule(model)
    model = generate_constraint_no_leave_final_depot_rule(model)
    model = generate_constraint_leave_original_depot_time_0(model)
    model = generate_constraint_too_late(model)
    model = generate_constraint_time_consistent(model)
    model = generate_constraint_no_self_loop(model)
    return model
   
def cover_customers_rule(m, j):
    sum_list = []
    # We do NOT include the final depot in this summation, hence sum up to m.num_customers+1
    for i in range(m.num_customers + 1):
        for t_ix in range(m.num_time_values):
            for s_ix in range(m.num_time_values):
                sum_list.extend([m.x[i,s_ix,j,t_ix]])
    customers_sum = pe.quicksum(sum_list)
    return customers_sum == 1
   
def generate_constraint_cover_customers(m):
    m.del_component('constraint_cover_customers')
    m.del_component('constraint_cover_customers_index')
    m.add_component('constraint_cover_customers', pe.Constraint(range(1, m.num_customers+1), rule = cover_customers_rule))
    return m

def flow_rule(m, i, s_ix):
    LHS_sum_list = []
    for j in range(m.num_customers + 1):
        for t_ix in range(m.num_time_values):
            LHS_sum_list.append(m.x[j,t_ix,i,s_ix])
    RHS_sum_list = []
    for j in range(1, m.num_customers+2):
        for t_ix in range(m.num_time_values):
            RHS_sum_list.append(m.x[i,s_ix,j,t_ix])
    LHS_sum = pe.quicksum(LHS_sum_list)
    RHS_sum = pe.quicksum(RHS_sum_list)
    return LHS_sum == RHS_sum
   
def generate_constraint_flow(m):
    m.del_component('constraint_flow')
    m.del_component('constraint_flow_index')
    # We only generate this for customer nodes hence range(1, m.num_customers+1)
    m.add_component('constraint_flow', pe.Constraint(range(1, m.num_customers+1), range(m.num_time_values), rule = flow_rule))
    return m

def no_enter_original_depot_rule(m,i, s_ix, t_ix):
    return m.x[i, s_ix, 0, t_ix] == 0
   
def generate_constraint_no_enter_original_depot_rule(m):
    m.del_component('constraint_no_enter_original_depot')
    m.del_component('constraint_no_enter_original_depot_index')
    m.add_component('constraint_no_enter_original_depot', pe.Constraint(range(m.num_customers + 2), range(m.num_time_values), range(m.num_time_values), rule = no_enter_original_depot_rule))
    return m

def no_leave_final_depot_rule(m, j, s_ix, t_ix):
    N = m.num_customers + 1
    return m.x[N, s_ix, j, t_ix] == 0
   
def generate_constraint_no_leave_final_depot_rule(m):
    m.del_component('constraint_no_leave_final_depot')
    m.del_component('constraint_no_leave_final_depot_index')
    m.add_component('constraint_no_leave_final_depot', pe.Constraint(range(m.num_customers + 2), range(m.num_time_values), range(m.num_time_values), rule = no_leave_final_depot_rule))
    return m

def leave_original_depot_time_0_rule(m, j, s_ix, t_ix):
    if s_ix==0:
        return pe.Constraint.Skip
    return m.x[0, s_ix, j, t_ix] == 0
   
def generate_constraint_leave_original_depot_time_0(m):
    m.del_component('constraint_leave_original_depot_time_0')
    m.del_component('constraint_leave_original_depot_time_0_index')
    m.add_component('constraint_leave_original_depot_time_0', pe.Constraint(range(m.num_customers + 2), range(m.num_time_values), range(m.num_time_values), rule = leave_original_depot_time_0_rule))
    return m

def get_b_j(m, i, j, s):
    e_j = m.time_table['e_i'].values[j]
    d_ij = m.distance_matrix[i,j]
    first_arg = e_j
    second_arg = s + d_ij
    return max(first_arg, second_arg)

def check_too_late(m, i, s_ix, j, t_ix):
    s = m.time_values[s_ix]
    l_j = m.time_table['l_i'].values[j]
    b_j = get_b_j(m, i, j, s)
    if  b_j > l_j:
        return True
    else:
        return False

def too_late_rule(m, i, s_ix, j, t_ix):
    infeasible = check_too_late(m,i,s_ix,j,t_ix)
    if infeasible:
      return m.x[i, s_ix, j, t_ix] == 0
    else:
      return pe.Constraint.Skip
   
def generate_constraint_too_late(m):
    m.del_component('constraint_too_late')
    m.del_component('constraint_too_late_index')
    m.add_component('constraint_too_late', pe.Constraint(range(1, m.num_customers+1), range(m.num_time_values), range(1,m.num_customers+1), range(m.num_time_values), rule = too_late_rule))
    return m

def check_time_consistent(m, i, s_ix, j, t_ix):
    s = m.time_values[s_ix]
    t = m.time_values[t_ix]
    s_j = m.time_table['s_i'].values[j]
    b_j = get_b_j(m, i, j, s)
    if  t < b_j + s_j:
        return True
    else:
        return False

def time_consistent_rule(m, i, s_ix, j, t_ix):
    infeasible = check_time_consistent(m,i,s_ix,j,t_ix)
    if infeasible:
      return m.x[i, s_ix, j, t_ix] == 0
    else:
      return pe.Constraint.Skip
   
def generate_constraint_time_consistent(m):
    m.del_component('constraint_time_consistent')
    m.del_component('constraint_time_consistent_index')
    m.add_component('constraint_time_consistent', pe.Constraint(range(1,m.num_customers+1), range(m.num_time_values), range(1,m.num_customers+1), range(m.num_time_values), rule = time_consistent_rule))
    return m

def no_self_loop_rule(m, s_ix, j, t_ix):
    return m.x[j, s_ix, j, t_ix] == 0
   
def generate_constraint_no_self_loop(m):
    m.del_component('constraint_no_self_loop')
    m.del_component('constraint_no_self_loop_index')
    m.add_component('constraint_no_self_loop', pe.Constraint(range(m.num_time_values), range(m.num_customers), range(m.num_time_values), rule = no_self_loop_rule))
    return m

def first_stage_purchases_rule(m, k, t, p, j):
     # return m.x[0, k, t, p, 0, j]*(1 - m.y[t,p]) == 0
     return m.x[0, k, t, p, 0, j] - m.y[t,p] <= 0
   

def constraint_consistent_rule(m, s, k, t, p, i, j):
    time_table_k = m.scenarios[k]['time_table']
    distance_matrix_k = m.scenarios[k]['distance_matrix']
    num_nodes = len(time_table_k) - 2
    if i == j:
      return pe.Constraint.Skip
    if i >= num_nodes + 2 or j >= num_nodes + 2:
      return pe.Constraint.Skip

    s_i = time_table_k.loc[i].s_i
    d_ij = distance_matrix_k[i, j]
    return m.t[s, k, t, p, i] + s_i + d_ij <= m.t[s, k, t, p, j] + m.M*(1 - m.x[s, k, t, p, i, j])
   
def generate_constraint_consistent(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_consistent')
    m.del_component('constraint_consistent_index')
    m.add_component('constraint_consistent', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(m.max_num_entries), range(m.max_num_entries), rule = constraint_consistent_rule))
    return m

def leave_original_depot_once_rule(m, s, k, t, p):
    time_table_k = m.scenarios[k]['time_table']
    sum_list = []
    # do not check j == 0 (original depot) because m.x[t, p, 0, 0]==0 because we already prevent self-loops in the constraint "no_self_loops"
    # no need to check j=N because that's sub-optimal obviously.
    for j in range(1, len(time_table_k)-1):
      sum_list.append(m.x[s, k, t, p, 0, j])
    leave_original_depot_sum = pe.quicksum(sum_list)
    return leave_original_depot_sum <= 1
   
def generate_constraint_leave_original_depot_once(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_leave_original_depot_once')
    m.del_component('constraint_leave_original_depot_once_index')
    m.add_component('constraint_leave_original_depot_once', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), rule = leave_original_depot_once_rule))
    return m

def robust_rule(m, k):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    sum_list = []
    T = pe.value(m.T)
    P = pe.value(m.P)
    for t in range(T):
      for p in range(P):
        sum_list.append(m.scenarios[k]['c_0']*m.y[t, p])
        # do not include i=N in the summation.  We can include j=0, because it's constrained to be 0 anyway by the "no self loops" constraint.
        for j in range(num_nodes + 1):
          sum_list.append(m.scenarios[k]['sigma']*m.x[1, k, t, p, 0, j])
    return pe.quicksum(sum_list) <= m.z
  
def generate_constraint_robust(m):
  m.del_component('robust')
  m.del_component('robust_index')
  m.add_component('robust', pe.Constraint(range(m.num_scenarios), rule = robust_rule))
  return m 


