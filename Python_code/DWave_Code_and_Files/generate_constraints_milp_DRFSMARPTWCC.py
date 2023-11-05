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
    model = generate_constraint_robust(model)
    model = generate_constraint_cover_req_arcs(model)
    model = generate_constraint_compatibility(model)
    model = generate_constraint_flow(model)
    model = generate_constraint_consistent(model)
    model = generate_constraint_time_window_a(model)
    model = generate_constraint_time_window_b(model)
    model = generate_constraint_no_self_loop(model)
    model = generate_constraint_first_stage_purchases(model)
    #model = generate_constraint_subtour_elim(model)
    model = generate_constraint_no_leave_final_depot_rule(model)
    model = generate_constraint_leave_original_depot_once(model)
    model = generate_constraint_no_enter_original_depot_rule(model)
    return model
   
def cover_req_arcs_rule(m, k, j):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    if any([j in [0, num_nodes + 1], j >= num_nodes + 1]):
      return pe.Constraint.Skip
    else:
      sum_list = []
      T = pe.value(m.T)
      P = pe.value(m.P)
      for t in range(T):
        for p in range(P):
          # do not include i=N in the summation
          for i in range(num_nodes + 1):
            sum_list.extend([m.x[0, k, t, p, i, j], m.x[1, k, t, p, i, j]])
      req_arcs_sum = pe.quicksum(sum_list)
      return req_arcs_sum >= 1
   
def generate_constraint_cover_req_arcs(m):
    m.del_component('constraint_cover_req_arcs')
    m.del_component('constraint_cover_req_arcs_index')
    m.add_component('constraint_cover_req_arcs', pe.Constraint(range(m.num_scenarios), range(m.max_num_entries), rule = cover_req_arcs_rule))
    return m

def compatibility_rule(m, s, k, t, p, j):
    # first, retrieve the number of nodes for scenario k
    time_table_k = m.scenarios[k]['time_table']
    # no need to check j==N because everthing is compatible with final depot
    if j == 0 or j == len(time_table_k)-1:
      return pe.Constraint.Skip
    else:
      sum_list=[]
      # do not check i == N (final depot) because m.x[t, p, N, j]==0 because nothing leaves final depot.
      for i in range(len(time_table_k)-1):
        if i==j:
          continue
        sum_list.append(m.x[s, k, t, p, i, j])
      comp_arcs_sum = pe.quicksum(sum_list)
      return comp_arcs_sum <= m.r_matrix[k, j, t]

def generate_constraint_compatibility(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('compatibility')
    m.del_component('compatibility_index')
    m.add_component('compatibility', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(1, m.max_num_entries-1), rule = compatibility_rule))
    return m

def time_window_a_rule(m, s, k, t, p, j):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    if j == 0 or j >= num_nodes + 2:
      return pe.Constraint.Skip
    else:
      e_i = time_table_k.loc[j].e_i
      return m.t[s, k, t, p, j] >= e_i
   
def generate_constraint_time_window_a(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_time_window_a')
    m.del_component('constraint_time_window_a_index')
    m.add_component('constraint_time_window_a', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(m.max_num_entries), rule = time_window_a_rule))
    return m

def time_window_b_rule(m, s, k, t, p, j):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    if j == 0 or j >= num_nodes + 2:
      return pe.Constraint.Skip
    else:
      l_i = time_table_k.loc[j].l_i
      return m.t[s, k, t, p, j] <= l_i
   
def generate_constraint_time_window_b(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_time_window_b')
    m.del_component('constraint_time_window_b_index')
    m.add_component('constraint_time_window_b', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(m.max_num_entries), rule = time_window_b_rule))
    return m

def flow_rule(m, s, k, t, p, j):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    if any([j in [0, num_nodes + 1], j >= num_nodes + 1]):
      return pe.Constraint.Skip
    LHS_sum_list = []
    for i in range(0, num_nodes + 1):
      if i==j:
        continue
      LHS_sum_list.append(m.x[s, k, t, p, i, j])
    LHS_sum = pe.quicksum(LHS_sum_list)
    RHS_sum_list = []
    for i in range(1, num_nodes + 2):
      if i==j:
        continue
      RHS_sum_list.append(m.x[s, k, t, p, j, i])
    RHS_sum = pe.quicksum(RHS_sum_list)
    return LHS_sum == RHS_sum
   
def generate_constraint_flow(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_flow')
    m.del_component('constraint_flow_index')
    #  use m.max_num_entries - 1 because we only generate this for customer nodes, even for the scenario with most entries
    m.add_component('constraint_flow', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(1, m.max_num_entries - 1), rule = flow_rule))
    return m

def no_self_loop_rule(m, s, k, t, p, j):
    return m.x[s, k, t, p, j, j] == 0
   
def generate_constraint_no_self_loop(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_no_self_loop')
    m.del_component('constraint_no_self_loop_index')
    m.add_component('constraint_no_self_loop', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(m.max_num_entries), rule = no_self_loop_rule))
    return m

def first_stage_purchases_rule(m, k, t, p, j):
     # return m.x[0, k, t, p, 0, j]*(1 - m.y[t,p]) == 0
     return m.x[0, k, t, p, 0, j] - m.y[t,p] <= 0
   
def generate_constraint_first_stage_purchases(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_first_stage_purchases')
    m.del_component('constraint_first_stage_purchases_index')
    m.add_component('constraint_first_stage_purchases', pe.Constraint(range(m.num_scenarios), range(T), range(P), range(m.max_num_entries), rule = first_stage_purchases_rule))
    return m

def subtour_elim_rule(m, s, k, t, p, u):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    vertex_powerset = m.scenarios[k]['vertex_powerset']
    if u <= num_nodes:
      return pe.Constraint.Skip
    if u >= len(vertex_powerset):
      return pe.Constraint.Skip
    else:
      vertex_subset = vertex_powerset[u]
      sum_list = []
      for atuple in itertools.permutations(vertex_subset, 2):
        i = atuple[0]
        j = atuple[1]
        if i==j:
          continue
        else:
          sum_list.append(m.x[s, k, t, p, i, j])
      subtour_sum = pe.quicksum(sum_list)
      return subtour_sum <= len(vertex_subset) - 1
   
def generate_constraint_subtour_elim(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_subtour_elim')
    m.del_component('constraint_subtour_elim_index')
    m.add_component('constraint_subtour_elim', pe.Constraint(range(m.num_stages),range(m.num_scenarios), range(T), range(P), range(m.max_num_subsets), rule = subtour_elim_rule))
    return m

def no_enter_original_depot_rule(m, s, k, t, p, j):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    if j >= num_nodes + 2:
      return pe.Constraint.Skip
    else:
      return m.x[s, k, t, p, j, 0] == 0
   
def generate_constraint_no_enter_original_depot_rule(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_no_enter_original_depot')
    m.del_component('constraint_no_enter_original_depot_index')
    m.add_component('constraint_no_enter_original_depot', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(m.max_num_entries), rule = no_enter_original_depot_rule))
    return m

def no_leave_final_depot_rule(m, s, k, t, p, j):
    time_table_k = m.scenarios[k]['time_table']
    num_nodes = len(time_table_k) - 2
    if j >= num_nodes + 2:
      return pe.Constraint.Skip
    else:
      return m.x[s, k, t, p, num_nodes + 1, j] == 0
   
def generate_constraint_no_leave_final_depot_rule(m):
    T = pe.value(m.T)
    P = pe.value(m.P)
    m.del_component('constraint_no_leave_final_depot')
    m.del_component('constraint_no_leave_final_depot_index')
    m.add_component('constraint_no_leave_final_depot', pe.Constraint(range(m.num_stages), range(m.num_scenarios), range(T), range(P), range(m.max_num_entries), rule = no_leave_final_depot_rule))
    return m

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


