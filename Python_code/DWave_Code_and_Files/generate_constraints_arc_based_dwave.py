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

def generate_constraints(bqm_model_arc_based):
    constr_cover_customers = generate_constraint_cover_customers(bqm_model_arc_based)
    # start here
    constr_flow = generate_constraint_flow(bqm_model_arc_based)
#    bqm_model = generate_constraint_no_enter_original_depot_rule(bqm_model)
#    bqm_model = generate_constraint_no_leave_final_depot_rule(bqm_model)
#    bqm_model = generate_constraint_leave_original_depot_time_0(bqm_model)
#    bqm_model = generate_constraint_too_late(bqm_model)
#    bqm_model = generate_constraint_time_consistent(bqm_model)
#    bqm_model = generate_constraint_no_self_loop(bqm_model)
    H_constr = constr_cover_customers + constr_flow
    return H_constr
 
def get_cover_customers_dict(bqm_model, j):
    cover_customers_dict = {}
    # We do NOT include the final depot in this summation, hence sum up to m.num_customers+1
    for i in range(bqm_model.num_customers + 1):
        for t_ix in range(bqm_model.num_time_values):
            for s_ix in range(bqm_model.num_time_values):
                 cover_customers_dict['x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)]=1
    return cover_customers_dict
 
def generate_constraint_cover_customers(bqm_model):
    for ix,j in enumerate(range(1, bqm_model.num_customers + 1)):
        cover_customers_dict = get_cover_customers_dict(bqm_model, j)
        offset = -1
        #if ix==0:
        #    bqm_cover_customers = BinaryQuadraticModel(cover_customers_dict, {}, offset, 'BINARY')
        #else:
        new_bqm = BinaryQuadraticModel(cover_customers_dict, {}, offset, 'BINARY')
        bqm_model.update(new_bqm)
    return bqm_model

def flow_rule(bqm_model, i, s_ix):
    LHS_flow_dict = {}
    for j in range(bqm_model.num_customers + 1):
        for t_ix in range(bqm_model.num_time_values):
            LHS_flow_dict['x_'+str(j)+'_'+str(t_ix)+'_'+str(i)+'_'+str(s_ix)]=1

    RHS_flow_dict = []
    for j in range(1, bqm_model.num_customers+2):
        for t_ix in range(bqm_model.num_time_values):
            RHS_flow_dict['x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)]=-1
    return LHS_flow_dict, RHS_flow_dict
   
def generate_constraint_flow(bqm_model):
    for i in range(1, bqm_model.num_customers+1):
        for s_ix in  range(bqm_model.num_time_values):
            LHS_flow_dict, RHS_flow_dict = flow_rule(bqm_model, i, s_ix)
            new_bqm = BinaryQuadraticModel(LHS_flow_dict, {}, offset, 'BINARY')
            bqm_model.update(new_bqm)
    return bqm_model


