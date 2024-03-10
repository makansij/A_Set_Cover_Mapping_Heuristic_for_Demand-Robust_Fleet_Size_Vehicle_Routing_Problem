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

def generate_constraint_cover_customers(bqm_arc_based_model):

def flow_constr_i_s_ix(bqm_arc_based_model, i, s_ix):
    return False 


