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

def generate_constraints(m):
    m = generate_constraint_coverage(m)
    m = generate_constraint_flow(m)
    m = generate_constraint_consistent(m)
    m = generate_constraint_time_window_a(m)
    m = generate_constraint_time_window_b(m)
    return m

def coverage_rule(m, i):
    sum_list = []
    for k in range(m.num_agents):
        for j in range(1, m.num_customers+2):
            if j==i:
                continue
            else:
                sum_list.append(m.x[k,i,j])
    return pe.quicksum(sum_list) == 1

def generate_constraint_coverage(m):
    m.del_component('coverage_constraint')
    m.del_component('coverage_constraint_index')
    m.add_component('coverage_constraint', pe.Constraint(range(1, m.num_customers+1), rule = coverage_rule))
    return m

def get_LHS_sum(m, k, i):
    sum_list = []
    for j in range(m.num_customers+1):
        if j==i:
            continue
        else:
            sum_list.append(m.x[k,j,i])
    return pe.quicksum(sum_list)

def get_RHS_sum(m, k, i):
    sum_list = []
    for j in range(1, m.num_customers+2):
        if j==i:
            continue
        else:
            sum_list.append(m.x[k,i,j])
    return pe.quicksum(sum_list)

def flow_rule(m, k, i):
    LHS_sum= get_LHS_sum(m, k, i)
    RHS_sum= get_RHS_sum(m, k, i)
    return LHS_sum - RHS_sum == 0

def generate_constraint_flow(m):
    m.del_component('flow_constraint')
    m.del_component('flow_constraint_index')
    m.add_component('flow_constraint', pe.Constraint(range(m.num_agents), range(1, m.num_customers+1), rule = flow_rule))
    return m

def constraint_consistent_rule(m, k, i, j):
    if i == j:
      return pe.Constraint.Skip
    s_i = m.time_table.loc[i].s_i
    d_ij = m.distance_matrix[i, j]
    return m.t[k,i] + s_i + d_ij <= m.t[k,j] + m.M*(1 - m.x[k,i,j])

def generate_constraint_consistent(m):
    m.del_component('constraint_consistent')
    m.del_component('constraint_consistent_index')
    m.add_component('constraint_consistent', pe.Constraint(range(m.num_agents), range(1, m.num_customers+1), range(1, m.num_customers+1), rule = constraint_consistent_rule))
    return m

def time_window_a_rule(m, k, i):
    time_table = m.time_table
    e_i = time_table.loc[i].e_i
    return m.t[k, i] >= e_i

def generate_constraint_time_window_a(m):
    m.del_component('constraint_time_window_a')
    m.del_component('constraint_time_window_a_index')
    m.add_component('constraint_time_window_a', pe.Constraint(range(m.num_agents), range(1, m.num_customers+1), rule = time_window_a_rule))
    return m

def time_window_b_rule(m, k, i):
    time_table = m.time_table
    l_i = time_table.loc[i].l_i
    return m.t[k, i] <= l_i

def generate_constraint_time_window_b(m):
    m.del_component('constraint_time_window_b')
#    for k in range(m.num_agents):
#        for i in range(m.num_customers):
#            m.del_component('constraint_time_window_b_index_'+str(k)+'_'+str(i))
    m.del_component('constraint_time_window_b_index')
    m.add_component('constraint_time_window_b', pe.Constraint(range(m.num_agents), range(1, m.num_customers+1), rule = time_window_b_rule))
    return m
