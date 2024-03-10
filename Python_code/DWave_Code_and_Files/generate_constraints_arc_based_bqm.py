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

def generate_constraints(bqm):
    #bqm = generate_constraint_cover_customers(bqm)
    bqm = generate_constraint_flow(bqm)
    return bqm

def generate_constraint_cover_customers(bqm):
    for j in range(bqm.num_customers):
        bqm = gen_constr_coverage_j(bqm, j)
    return bqm

def gen_constr_coverage_j(bqm, j):
    bqm = get_term_1_coverage(bqm, j)
    bqm = get_term_2_coverage(bqm, j)
    return bqm 

 def get_term_1_coverage_j(bqm, j):
    N = bqm.num_customers+1

    def is_included(x):
        cond1 = x[0]!=N
        cond2 = x[0]!=x[2]
        cond3 = x[0]!=x[2]
        
    #filtered_list = filter(lambda x: is_included
    ## TODO: FINISH
    return bqm

def generate_constraint_flow_customers(bqm):
    for i in range(bqm.num_customers):
        for s_ix in range(bqm.num_time_values):
            bqm = gen_constr_flow_i_s_ix(bqm, i, s_ix)
    return bqm

def gen_constr_flow_i_s_ix(bqm, i, s_ix):
    bqm = get_term_1_flow(bqm, i, s_ix)
    bqm = get_term_2_flow(bqm, i, s_ix)
    return bqm 

def get_term_1_flow(bqm, i, s_ix):
    for j in range(bqm.num_customers+1):
        if j==i:
            continue
        for t_ix in range(bqm.num_time_values):
            ix = bqm.tuple_to_ix_dict[(j, t_ix, i, s_ix)]
            ix_list.append(ix)
    qubo_dict=dict(zip(ix_list,[1]*len(ix_list)))
    qubo_dict_term_1 = BinaryQuadraticModel.from_qubo(qubo_dict)
    bqm.update(qubo_dict_term_1)      
     
    return bqm
