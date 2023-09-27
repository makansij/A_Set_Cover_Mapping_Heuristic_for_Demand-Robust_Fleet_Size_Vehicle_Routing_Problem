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
    
def generate_constraint_cover_req_arcs_nominal_nodes(m):
    
    
