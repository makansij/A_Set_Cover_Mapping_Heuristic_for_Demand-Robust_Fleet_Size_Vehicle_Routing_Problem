#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import itertools
from itertools import chain, combinations

def generate_constraints(model):
    model = generate_constraint_coverage(model)
    model = generate_constraint_robust(model)
    return model

def coverage_rule(m, a_ix, e):
    # The way to read this is:  
    # For scenario a_ix (whose indexing starts at 0), examine all of its elements.  
    # For each of the sets S containing those elements (indexed starting at 0), sum over the ones containing element "e".  
    # Do that sum for first stage, as well as scenario a_ix.  Set >= 1.
    # get element from universe
    #if a_ix==0 and e==1:
    #  import pdb
    #  pdb.set_trace()
    A_curr = m.A[a_ix]
    elm = m.U.at(e)
    if elm not in A_curr:
        return pe.Constraint.Skip
    else:
        sum_first_stage = get_sum_first_stage(m, elm)
        sum_second_stage = get_sum_second_stage(m, elm, a_ix)
        return sum_first_stage + sum_second_stage >= 1

def get_sum_first_stage(m, elm):
    sum_list = []
    for s in range(m.num_sets):
        S = m.S[s].value
        if elm in S:
            sum_list.append(m.x[0, s]) 
    return pe.quicksum(sum_list)
    
def get_sum_second_stage(m, elm, a_ix):
    sum_list = []
    for s in range(m.num_sets):
        S = m.S[s].value
        if elm in S:
            # need to increase by 1 because indices for scenarios start at 1.  0 is for first stage.
            sum_list.append(m.x[a_ix + 1, s])
    return pe.quicksum(sum_list)
    
def generate_constraint_coverage(m):
    m.del_component('coverage_constraint')
    m.del_component('coverage_constraint_index')
    m.add_component('coverage_constraint', pe.Constraint(range(m.num_scenarios), range(1, len(m.U)+1), rule = coverage_rule))
    return m

def robust_rule(m, a_ix):
  sum_list = []
  for s in range(m.num_sets):
    S = m.S[s].value
    sum_list.append(m.c_0[s]*(m.x[0, s] + m.sigma[a_ix].value*m.x[a_ix + 1, s]))
  return pe.quicksum(sum_list) <= m.z
  
def generate_constraint_robust(m):
  m.del_component('robust')
  m.del_component('robust_index')
  m.add_component('robust', pe.Constraint(range(m.num_scenarios), rule = robust_rule))
  return m 
