#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time

from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np
import networkx as nx

import utils 
import generate_constraints_arc_based_dwave_pruned_cqm as gen_constr
import generate_objective_arc_based_dwave_pruned_cqm as gen_obj


def solve_greedy(time_table, distance_matrix, dwave=False, sampler=None):
    final_paths = []
    sampler = LeapHybridCQMSampler()

    # get initial cqm
    cqm_model = get_cqm(time_table, distance_matrix)
    sampleset = sampler.sample_cqm(cqm_model)
   
    k=0 
    while not STOP:
        if k!=0:
            sampleset = sampler.sample_cqm(cqm_model)
        paths = get_paths(cqm_model, sampleset)
        final_paths = update_paths(final_paths, cqm_model)
        cqm_model = prune_vars_and_remove_constraints(cqm_model, paths)

        STOP = check_stopping_conditions(cqm_model) 
    return cqm_model
  
def get_polytree(sample):
    selected_vars = filter(lambda item: item[1]==1.0, sample.items())
    lst = []
    for atuple in selected_vars:
        var_string=atuple[0]
        split_string = var_string.split('_')
        first_term = '_'.join(split_string[:3])
        second_term = '_'.join(split_string[3:])
        lst.append((first_term, second_term))
        
    d = {}
    for i,j in lst:
        d.setdefault(i, set()).add((i, j))

    G = nx.DiGraph()
    G.add_nodes_from(lst)
    G.add_edges_from(((i, j), k) for i, j in lst if j in d for k in d[j])
    return G

def get_longest_paths(G):
    # for now, just the longest path, in future maybe multiple paths
    longest_path = nx.dag_longest_path(G)
    return longest_path
 
def get_paths(cqm_model, sampleset):
    sample = sampleset.first.sample
    polytree = get_polytree(sample)
    paths = get_longest_paths(polytree)
    return paths

def get_ix_based_path(longest_paths):    
    ix_based_path = []
    for atuple in longest_paths:
        new_tuple = tuple(atuple[0][2:].split('_'))
        ix_based_path.append(new_tuple)
    ix_based_path.append(tuple(longest_paths[-1][-1].split('_')))
    return ix_based_path

def fix_path_variable(cqm_model, ix, i, s, ix_based_path):
    i_s='_'.join(ix_based_path[ix])
    j_t='_'.join(ix_based_path[ix+1])
    var_string = 'x_'+i_s+'_'+j_t
    cqm_model.fix_variable(var_string, 1)
    return cqm_model

def remove_constr_cover_customers_in_path(cqm_model, ix, i, s, ix_based_path):
    try:
        cqm_model.remove_constraint('cover_customers_'+str(i), cascade=True)
    except:
        pass
    return cqm_model

def fix_outgoing_variables(cqm_model, ix, i, s, ix_based_path):    
    curr_i = str(i)
    curr_s = str(s)

    if ix!=len(ix_based_path)-1:
        next_i = ix_based_path[ix + 1][0]
        next_s = ix_based_path[ix + 1][1]
        for var in filter(lambda var_string: all([var_string[2:][0]==curr_i, var_string[2:][2]==curr_s]) and any([var_string[2:][4]!=next_i, var_string[2:][6]!=next_s]), list(cqm_model.variables)):
            cqm_model.fix_variable(var, 0)
    
    # for incoming variables, we know we cannot leave customer i at any other time except s.
    for var in filter(lambda var_string: all([var_string[2:][0]==curr_i, var_string[2:][2]!=curr_s]), list(cqm_model.variables)):
        cqm_model.fix_variable(var, 0)
    return cqm_model

def fix_incoming_variables(cqm_model, ix, i, s, ix_based_path):    
    curr_i = str(i)
    curr_s = str(s)
    
    if ix != 0:
        prev_i = ix_based_path[ix - 1][0]
        prev_s = ix_based_path[ix - 1][1]
        for var in filter(lambda var_string: all([var_string[2:][4]==curr_i, var_string[2:][6]==curr_s]) and any([var_string[2:][0]!=prev_i, var_string[2:][2]!=prev_s]), list(cqm_model.variables)):
            try:
                cqm_model.fix_variable(var, 0)
            except:
                pass
    
    # for incoming variables, we know we cannot leave customer j at any other time except s.
    for var in filter(lambda var_string: all([var_string[2:][4]==curr_i, var_string[2:][6]!=curr_s]), list(cqm_model.variables)):
        try:
            cqm_model.fix_variable(var, 0)
        except:
            pass
    return cqm_model

def remove_flow_constraints(cqm_model, ix, i, s, ix_based_path): 
    curr_i = str(i)
    curr_s = str(s)
    for var in filter(lambda var_string: all([var_string[2:][0]==curr_i, var_string[2:][2]!=curr_s]), list(cqm_model.variables)):
        i=var[2:][0]
        s=var[2:][2]
        constr_label = 'constr_flow_i='+str(i)+'_s_ix='+str(s)
        try:
            cqm_model.remove_constraint(constr_label, cascade=True)
        except:
            pass
    return cqm_model

def prune_vars_and_remove_constraints(cqm_model, longest_paths):
    # deal with path variables
    ix_based_path = get_ix_based_path(longest_paths)
    N = cqm_model.num_customers+1
    for ix, (i,s) in enumerate(ix_based_path):
        # remove constraints first,
        if ix!= 0:
            if all([int(i)!=N, int(i)!=0]):
                cqm_model = remove_constr_cover_customers_in_path(cqm_model, ix, i, s, ix_based_path)

        if all([i!=0, i!=N]):
            cqm_model = remove_flow_constraints(cqm_model, ix, i, s, ix_based_path)

        cqm_model = fix_outgoing_variables(cqm_model, ix, i, s, ix_based_path)
        cqm_model = fix_incoming_variables(cqm_model, ix, i, s, ix_based_path)
        if ix!= len(ix_based_path)-1:
            # this method concatenates the current and next elements in the ix_based_path, so that's why we only do this for ix!=len(ix_based_path-1)
            cqm_model = fix_path_variable(cqm_model, ix, i, s, ix_based_path)

    return cqm_model

def get_cqm(time_table, distance_matrix):
    cqm_model = utils.setup_model_arc_based_dwave_cqm(time_table, distance_matrix)
    cqm_model = gen_constr.generate_constraints(cqm_model)
    cqm_model = gen_obj.generate_objective(cqm_model)
    return cqm_model

