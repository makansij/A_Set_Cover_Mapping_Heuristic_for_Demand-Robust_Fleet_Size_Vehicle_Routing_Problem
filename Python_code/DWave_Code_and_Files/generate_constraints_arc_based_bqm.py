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
    bqm = generate_constraint_cover_customers(bqm)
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

 def get_term_1_flow(bqm, j):
    N = bqm.num_customers+1

    def is_included(x):
        cond1 = x[0]!=N
        cond2 = x[0]!=x[2]
        cond3 = x[0]!=x[2]
        
    #filtered_list = filter(lambda x: is_included
    ## TODO: fFINISH
    return bqm
