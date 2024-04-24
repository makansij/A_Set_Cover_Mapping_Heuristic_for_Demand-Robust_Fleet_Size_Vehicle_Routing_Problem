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

def generate_constraints(bqm_model, penalty):
    bqm_model = generate_constraint_cover_customers(bqm_model, penalty=100.0)
    bqm_model = generate_constraint_flow(bqm_model, penalty=100.0)
    return bqm_model

def generate_constraint_cover_customers(bqm_model, penalty=100.0):                                                       
    # We do NOT include the final depot in this summation, hence sum up to m.num_customers+1              
    # for now, hack it and use same penalty for all j: 
    for j in range(1, bqm_model.num_customers+1):                                                         
        sum_list = cover_customers(bqm_model, j)                                                          
        bqm_model.add_linear_equality_constraint(sum_list, lagrange_multiplier=penalty, constant = -1)          
    return bqm_model                                                                                      
                                                                                                          
def cover_customers(bqm_model, j):                                                                        
    sum_list = []                                                                                         
    for i in range(bqm_model.num_customers+1):                                                            
        for s_ix in range(bqm_model.num_time_values):                                                     
            for t_ix in range(bqm_model.num_time_values):                                                 
                if is_fixed(bqm_model, i, s_ix, j, t_ix):                                                 
                    continue                                                                              
                else:                                                                                     
                    var_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)                         
                    sum_list.append((var_string, 1))                                                      
    return sum_list
def get_LHS_sum(bqm_model, i, s_ix):
    sum_list = []
    for j in range(bqm_model.num_customers+1):
        for t_ix in range(bqm_model.num_time_values):
            if gen_constr.is_fixed(bqm_model, j, t_ix, i, s_ix):
                continue
            else:
                var_string='x_'+str(j)+'_'+str(t_ix)+'_'+str(i)+'_'+str(s_ix)
                sum_list.append((var_string, 1))
    return sum_list

def get_RHS_sum(bqm_model, i, s_ix):
    sum_list = []
    for j in range(1, bqm_model.num_customers+2):
        for t_ix in range(bqm_model.num_time_values):
            if gen_constr.is_fixed(bqm_model, i, s_ix, j, t_ix):
                continue
            else:
                var_string='x_'+str(i)+'_'+str(s_ix)+'_'+str(j)+'_'+str(t_ix)
                # ==== don't forget -1 for RHS! ======
                sum_list.append((var_string, -1))
    return sum_list

def flow_constr_i_s_ix(bqm_model, penalty_flow_i_s, i, s_ix):
    LHS_sum_list= get_LHS_sum(bqm_model, i, s_ix)
    RHS_sum_list= get_RHS_sum(bqm_model, i, s_ix)
    bqm_model.add_linear_equality_constraint(LHS_sum_list + RHS_sum_list, lagrange_multiplier=penalty_flow_i_s, constant=0)
    return bqm_model

def generate_constraint_flow(bqm_model, penalty=100.0):
    # hack for now
    penalty_flow_i_s = penalty
    for i in range(1, bqm_model.num_customers+1):
        for s_ix in  range(bqm_model.num_time_values):
            bqm_model = flow_constr_i_s_ix(bqm_model, penalty_flow_i_s, i, s_ix)
    return bqm_model

### ==== leaving this here in case we need to return to the dictionary, or "from_qubo" approach ====
#def generate_constraint_cover_customers(bqm):
#    for j in range(bqm.num_customers):
#        bqm = gen_constr_coverage_j(bqm, j)
#    return bqm
#
#def gen_constr_coverage_j(bqm, j):
#    bqm = get_term_1_coverage(bqm, j)
#    bqm = get_term_2_coverage(bqm, j)
#    return bqm 
#
# def get_term_1_coverage_j(bqm, j):
#    N = bqm.num_customers+1
#
#    def is_included(x):
#        cond1 = x[0]!=N
#        cond2 = x[0]!=x[2]
#        cond3 = x[0]!=x[2]
#        
#    #filtered_list = filter(lambda x: is_included
#    ## TODO: FINISH
#    return bqm
#
#def generate_constraint_flow_customers(bqm):
#    for i in range(bqm.num_customers):
#        for s_ix in range(bqm.num_time_values):
#            bqm = gen_constr_flow_i_s_ix(bqm, i, s_ix)
#    return bqm
#
#def gen_constr_flow_i_s_ix(bqm, i, s_ix):
#    bqm = get_term_1_flow(bqm, i, s_ix)
#    bqm = get_term_2_flow(bqm, i, s_ix)
#    return bqm 
#
#def get_term_1_flow(bqm, i, s_ix):
#    for j in range(bqm.num_customers+1):
#        if j==i:
#            continue
#        for t_ix in range(bqm.num_time_values):
#            ix = bqm.tuple_to_ix_dict[(j, t_ix, i, s_ix)]
#            ix_list.append(ix)
#    qubo_dict=dict(zip(ix_list,[1]*len(ix_list)))
#    qubo_dict_term_1 = BinaryQuadraticModel.from_qubo(qubo_dict)
#    bqm.update(qubo_dict_term_1)      
#     
#    return bqm
