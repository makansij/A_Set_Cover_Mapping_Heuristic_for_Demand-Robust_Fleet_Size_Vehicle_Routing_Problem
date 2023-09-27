#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import generate_constraints_relaxed_milp as gen_constr

def solve_nominal_milp(model):
    model = gen_constr(model)
    print('finished generating constraints')
    model = generate_objective(model)
    print('finished adding objective')

   
#def generate_objective(model):
    
