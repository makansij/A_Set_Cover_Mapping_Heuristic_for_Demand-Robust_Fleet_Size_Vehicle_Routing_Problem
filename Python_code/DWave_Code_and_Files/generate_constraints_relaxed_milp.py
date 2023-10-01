#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np


def generate_constraints(model):
    model = generate_constraint_cover_req_arcs_nominal_nodes(m)
    #model = generate_constraint_compatibility_nominal_nodes(m)
    #model = generate_constraint_flow_conservation_nominal_nodes(m)
    #model = generate_constraint_consistent_nominal_nodes(m)
    #model = generate_constraint_time_window_a_nominal_nodes(m)
    #model = generate_constraint_time_window_b_nominal_nodes(m)
   
def cover_req_arcs_rule(m, i):
    T = pe.value(m.T)
    P = pe.value(m.P)
    for t in range(T):
      for p in range(P):
        for i in range([0,])
    running_sum_u_i_j = pe.quicksum([running_sum_u_i_j, term_0_a_i_j, term_0_b_i_j])
   
def generate_constraint_cover_req_arcs(m):
    m.constraints_cover_req_arcs = pe.Constraint(range(m.num_nodes), rule = cover_req_arcs_rule)
    return m
    
