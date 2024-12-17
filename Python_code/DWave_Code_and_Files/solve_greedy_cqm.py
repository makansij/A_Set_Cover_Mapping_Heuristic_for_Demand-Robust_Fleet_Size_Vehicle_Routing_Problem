#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time

import dimod
from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from dwave.samplers import SimulatedAnnealingSampler
from dwave.embedding import embed_ising, unembed_sampleset
from dwave.embedding.chain_breaks import majority_vote
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np
import networkx as nx
from scipy.sparse import coo_array

import utils 
import generate_constraints_arc_based_dwave_pruned_cqm as gen_constr
import generate_objective_arc_based_dwave_pruned_cqm as gen_obj


class Path:

    def __init__(self, start, end):
        self.start = start  # e.g. ('0', '0')
        self.end = end  # e.g. ('4', '4')
        # E.g.  path = [('0', '0'), ('1', '1'), ('3', '3'), ('4', '4')]
        self.path = None # fill this in later 

def get_path_object(path):
    # path = [('0_0', '1_2'), ('1_2','3_3')] gets converted to [('0','0'), ('1','2'), ('3','3')]
    ix_based_path = get_ix_based_path(path)
    start = ix_based_path[0]
    end = ix_based_path[-1]
    new_path_obj = Path(start, end)
    new_path_obj.path = ix_based_path
    return new_path_obj

def get_sampleset(sampler, cqm_model, penalty=None): 
    import dwave.system
    import dwave.samplers
    print('======== versions are the following ==========')
    print('dimod.__version__ is ', dimod.__version__)
    print('dwave.system.__version__ is ', dwave.system.__version__)
    print('dwave.samplers.__version__ is ', dwave.samplers.__version__)
    print('getting sampleset')
    if sampler == 'LeapHybridCQMSampler':
        sampler = LeapHybridCQMSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')
        print('waiting for sampleset')
        sampleset = sampler.sample_cqm(cqm_model)
        sample_time = sampleset.info['run_time']*1e-6

    elif sampler == 'DWaveSampler':
        print('converting cqm_model into bqm and adding penalty....')
        print('penalty is ', penalty)
        (bqm, func) = dimod.cqm_to_bqm(cqm_model, lagrange_multiplier=penalty)
        print('number of variables is len(bqm.variables) =',len(bqm.variables))

        new_sampling = True
        if new_sampling:
            # ============ New way of sampling =========
            sampleset, avg_embedding_time = get_logical_sampleset(bqm)
            if sampleset=='None' and avg_embedding_time=='None':
                print('both sampleset and avg_embedding_time are None, so no valid embeddings were found')
                sample_time = 'None'
            else:
                sample_time = sampleset.info['timing']['qpu_access_time']*1e-6 + avg_embedding_time
        else:
            # ========== Previous way of sampling ============
            sampler = EmbeddingComposite(DWaveSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a'))
            sampleset = sampler.sample(bqm)
            sample_time = sampleset.info['timing']['qpu_access_time']*1e-6

    elif sampler == 'SAS':
        print('converting cqm_model into bqm and adding penalty....')
        print('penalty is ', penalty, flush=True)
        solve_start_time = time.time()
        (bqm, func) = dimod.cqm_to_bqm(cqm_model, lagrange_multiplier=penalty)
        print('number of variables is len(bqm.variables) =',len(bqm.variables))

        sampler = SimulatedAnnealingSampler()
        num_reads=10
        num_sweeps=1000
        #beta_schedule = [(0.0,0.0),(10.0,0.5),(110.0,0.5),(120.0,1.0)]
        print('sampling using SAS, with num_reads = ', num_reads, ' and num_sweeps=', num_sweeps)
        
        #sampleset = sampler.sample(bqm, num_reads=num_reads, num_sweeps=num_sweeps, beta_schedule = beta_schedule)
        sampleset = sampler.sample(bqm, num_reads=num_reads, num_sweeps=num_sweeps)
        solve_time = time.time() - solve_start_time
        sample_time = solve_time

    elif sampler == 'milp':
        # create milp
        pass
    return sampleset, sample_time


def solve_greedy(time_table, distance_matrix, dwave=False, sampler=None, multiple_paths=False, threshold=None, filter_flag=False, penalty=None, ignore_setup_time=False):
    start_setup_time = time.time()
    final_path_objects = []
    
    # get initial cqm
    print('setting up initial cqm')
    cqm_model = get_cqm(time_table, distance_matrix)
    end_setup_time = time.time()
    setup_time = end_setup_time - start_setup_time
    print('setup time was ', setup_time)

    sampleset, sample_time = get_sampleset(sampler, cqm_model, penalty=penalty)
    total_solve_time = 0
    STOP = False
    k=0
    while not STOP:
        print('Starting iteration number k=',k,'...')
        if k!=0:
            sampleset, sample_time = get_sampleset(sampler, cqm_model, penalty=penalty)
        start = time.time()
        print('\tgetting paths from the solution')
        start_time_get_paths = time.time()
        new_paths = get_paths(cqm_model, sampleset, multiple_paths=multiple_paths, threshold=threshold)
        end_time_get_paths = time.time()
        print('time to get paths was ', end_time_get_paths-start_time_get_paths)
        print('new_paths is ', new_paths)
        # check if paths are already a complete solution
        complete_solution = check_complete_solution(cqm_model, new_paths)
        if complete_solution:
            print('To write the code most generally, we would need to see if the final path objects AND the new_paths together make a complete solution. \n \
                  \t For now, however, we just check if the new_paths are a complete solution')
            final_path_objects = get_final_path_objects(new_paths)
            
            # get the times before breaking
            end = time.time()
            post_process_time = end - start
            print('sample_time time was ', sample_time)
            print('post_process time was ', post_process_time)
            curr_iter_solve_time = sample_time + post_process_time
            print('current iteration time was ', curr_iter_solve_time)
            total_solve_time += curr_iter_solve_time
            break
        print('\tupdating final_path_objects')
        start_time_incorporate_new_paths=time.time()
        if new_paths==[[]]:
            print('new_paths is empty, skipping update paths')
        else:
            new_path_objects = []
            for new_path in new_paths:
                new_path_objects.append(get_path_object(new_path))
            cqm_model, final_path_objects = incorporate_new_path_objects(cqm_model, final_path_objects, new_path_objects, filter_flag=False)
        end_time_incorporate_new_paths = time.time()
        print('time to incorporate new paths was ', end_time_incorporate_new_paths-start_time_incorporate_new_paths)
        ## debugging purposes
        print('the paths at current iteration are ')
        for final_path_obj in final_path_objects:
            print(final_path_obj.path)

        STOP = check_stopping_conditions(cqm_model)
        k +=1
        end = time.time()
        post_process_time = end - start
        print('sample_time time was ', sample_time)
        print('post_process time was ', post_process_time)
        curr_iter_solve_time = sample_time + post_process_time
        print('current iteration time was ', curr_iter_solve_time)
        total_solve_time += curr_iter_solve_time
 
    elapsed_time = setup_time +  total_solve_time
    if ignore_setup_time:
        print('since ignore_setup_time=True, then we subtract off setup time')
        print('reported time is ', elapsed_time - setup_time)
        elapsed_time = total_solve_time
    print('the paths are ')
    for final_path_obj in final_path_objects:
        print(final_path_obj.path)
    print('total elapsed time was ', elapsed_time)
    return cqm_model, final_path_objects, elapsed_time

def incorporate_new_path_objects(cqm_model, final_path_objects, new_path_objects, filter_flag=False):
    new_final_path_objects = []
    for i,new_path_object in enumerate(new_path_objects):
        start_time = time.time()
        # old_final_path_objects are updated if necessary, and new ones are created if necessary
        cqm_model, final_path_objects, new_final_path_objects_curr_iteration = update_paths_and_cqm_model(cqm_model, final_path_objects, new_path_object)
        new_final_path_objects = new_final_path_objects + new_final_path_objects_curr_iteration
        end_time = time.time()
        print('time to incorporate new_path_object ', i, ' was ', end_time-start_time)
    final_path_objects = final_path_objects + new_final_path_objects
    return cqm_model, final_path_objects

def get_polytree(sample):
    # lst = [('1_2','3_3'), ('3_3','4_4')]
    selected_vars = filter(lambda item: item[1]==1.0, sample.items())
    lst = []
    for atuple in selected_vars:
        var_string=atuple[0]
        first_term = '_'.join(var_string.split('_')[1:3])
        second_term = '_'.join(var_string.split('_')[3:])
        lst.append((first_term, second_term))
    
    d = {}
    for i,j in lst:
        d.setdefault(i, set()).add((i, j))
    
    G = nx.DiGraph()
    G.add_nodes_from(lst)
    G.add_edges_from(((i, j), k) for i, j in lst
                     if j in d for k in d[j])
    return G

def get_longest_paths(G):
    # for now, just the longest path, in future maybe multiple paths
    longest_path = nx.dag_longest_path(G)
    # E.g. longest_path =  [('1_1', '2_2'), ('2_2', '3_3')]
    return [longest_path]
 

def fix_path_variable(cqm_model, ix, i, s, ix_based_path):
    i_s='_'.join(ix_based_path[ix])
    j_t='_'.join(ix_based_path[ix+1])
    var_string = 'x_'+i_s+'_'+j_t
    try:
        cqm_model.fix_variable(var_string, 1)
    except:
        pass
    return cqm_model

def fix_outgoing_variables(cqm_model, ix, i, s, ix_based_path, concatenate_at_start, concatenate_at_end, new_path):
    curr_i = str(i)
    curr_s = str(s)
    if ix!=len(ix_based_path)-1:
        next_i = ix_based_path[ix + 1][0] 
        next_s = ix_based_path[ix + 1][1]
        for var in filter(lambda var_string: all([var_string.split('_')[1]==curr_i, var_string.split('_')[2]==curr_s]) and any([var_string.split('_')[3]!=next_i, var_string.split('_')[4]!=next_s]), list(cqm_model.variables)):
            try:
                cqm_model.fix_variable(var, 0)
            except:
                pass

    # for outgoing variables, we know we cannot leave customer i at any other time except s.
    for var in filter(lambda var_string: all([var_string.split('_')[1]==curr_i, var_string.split('_')[2]!=curr_s]), list(cqm_model.variables)):
        try:
            cqm_model.fix_variable(var, 0)
        except:
            pass
    return cqm_model

def fix_incoming_variables(cqm_model, ix, i, s, ix_based_path, concatenate_at_start, concatenate_at_end, new_path):
    curr_i = str(i)
    curr_s = str(s)        
    if ix != 0:
        prev_i = ix_based_path[ix - 1][0]
        prev_s = ix_based_path[ix - 1][1]
        for var in filter(lambda var_string: all([var_string.split('_')[3]==curr_i, var_string.split('_')[4]==curr_s]) and any([var_string.split('_')[1]!=prev_i, var_string.split('_')[2]!=prev_s]), list(cqm_model.variables)):
            try:
                cqm_model.fix_variable(var, 0)
            except:
                pass
    
    # for incoming variables, we know we cannot leave customer j at any other time except s.
    for var in filter(lambda var_string: all([var_string.split('_')[3]==curr_i, var_string.split('_')[4]!=curr_s]), list(cqm_model.variables)):
        try:
            cqm_model.fix_variable(var, 0)
        except:
            pass
    return cqm_model


def check_path_variable(cqm_model, var, ix, ix_based_path):
    if ix==len(ix_based_path)-1:
        return False
    else:
        i_s='_'.join(ix_based_path[ix])
        j_t='_'.join(ix_based_path[ix+1])
        var_string = 'x_'+i_s+'_'+j_t
        if var_string==var:
            try:
                cqm_model.fix_variable(var_string, 1)
            except: 
                pass
            return True

def check_path_variable_par(var, ix, ix_based_path):
    if ix==len(ix_based_path)-1:
        return False
    else:
        i_s='_'.join(ix_based_path[ix])
        j_t='_'.join(ix_based_path[ix+1])
        var_string = 'x_'+i_s+'_'+j_t
        if var_string==var:
            return True

def check_outgoing(curr_i, curr_s, ix, var, ix_based_path, cqm_model):
    N = cqm_model.num_customers+1
    # no such thing as variables outgoing from the final depot, so return False
    if curr_i == str(N):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_outgoing(curr_i, curr_s, ix, var, ix_based_path, cqm_model, interior_flag)
    if invalid_flow:
        try:
            cqm_model.fix_variable(var, 0)
        except:
            pass
        return True
    return False

def check_outgoing_par(curr_i, curr_s, ix, var, ix_based_path, N):
    # no such thing as variables outgoing from the final depot, so return False
    if curr_i == str(N):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_outgoing_par(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N)
    if invalid_flow:
        return True
    return False

def get_interior_flag(ix, ix_based_path):
    if ix in [0,len(ix_based_path)-1]:                                                                               
        return False
    else:
        return True

def check_invalid_flow_outgoing(curr_i, curr_s, ix, var, ix_based_path, cqm_model, interior_flag):
    i=var.split('_')[1]
    s=var.split('_')[2]
    j=var.split('_')[3]
    t=var.split('_')[4]
    if interior_flag:
        if all([i==curr_i, s!=curr_s]):
            # return True -> invalid flow by condition (1)
            return True
        next_i = ix_based_path[ix+1][0]
        next_s = ix_based_path[ix+1][1]
        if all([i==curr_i, s==curr_s]) and any([j!=next_i, t!=next_s]):
            # return True -> invalid flow by condition (2) 
            return True
    else:
        # print('exterior')
        # if ix is exterior, and curr_i is depot, then only need to check that if j,t is not equal to next element in ix_based_path
        N=cqm_model.num_customers+1
        if curr_i==str(N):
            print('something is wrong - it should never get here')
            return False
        if curr_i==str(0) and curr_s==str(0):
            next_i = ix_based_path[ix+1][0]
            next_s = ix_based_path[ix+1][1]
            if all([j==next_i, t!=next_s]):
                return True #-> invalid flow
        else: 
            if ix==0:
                if all([i==curr_i, s!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                next_i = ix_based_path[ix+1][0]
                next_s = ix_based_path[ix+1][1]
                if all([i==curr_i, s==curr_s]) and any([j!=next_i, t!=next_s]):
                    # return True -> invalid flow by condition (2) 
                    return True
            if ix==len(ix_based_path)-1:
                if all([i==curr_i, s!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                # return True -> invalid flow
    # if none of the conditions for pruning are met, then return False
    return False

def check_invalid_flow_outgoing_par(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N):
    i=var.split('_')[1]
    s=var.split('_')[2]
    j=var.split('_')[3]
    t=var.split('_')[4]
    if interior_flag:
        if all([i==curr_i, s!=curr_s]):
            # return True -> invalid flow by condition (1)
            return True
        next_i = ix_based_path[ix+1][0]
        next_s = ix_based_path[ix+1][1]
        if all([i==curr_i, s==curr_s]) and any([j!=next_i, t!=next_s]):
            # return True -> invalid flow by condition (2) 
            return True
    else:
        # print('exterior')
        # if ix is exterior, and curr_i is depot, then only need to check that if j,t is not equal to next element in ix_based_path
        if curr_i==str(N):
            print('something is wrong - it should never get here')
            return False
        if curr_i==str(0) and curr_s==str(0):
            next_i = ix_based_path[ix+1][0]
            next_s = ix_based_path[ix+1][1]
            if all([j==next_i, t!=next_s]):
                return True #-> invalid flow
        else: 
            if ix==0:
                if all([i==curr_i, s!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                next_i = ix_based_path[ix+1][0]
                next_s = ix_based_path[ix+1][1]
                if all([i==curr_i, s==curr_s]) and any([j!=next_i, t!=next_s]):
                    # return True -> invalid flow by condition (2) 
                    return True
            if ix==len(ix_based_path)-1:
                if all([i==curr_i, s!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                # return True -> invalid flow
    # if none of the conditions for pruning are met, then return False
    return False

def check_incoming(curr_i, curr_s, ix, var, ix_based_path, cqm_model):
    # no such thing as variables incoming into original depot, so return False
    if curr_i == str(0):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_incoming(curr_i, curr_s, ix, var, ix_based_path, cqm_model, interior_flag)
    if invalid_flow:
        try:
            cqm_model.fix_variable(var, 0)
        except:
            pass
        return True
    return False

def check_incoming_par(curr_i, curr_s, ix, var, ix_based_path, N):
    # no such thing as variables incoming into original depot, so return False
    if curr_i == str(0):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_incoming_par(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N)
    if invalid_flow:
        return True
    return False

def check_invalid_flow_incoming(curr_i, curr_s, ix, var, ix_based_path, cqm_model, interior_flag):
    N = cqm_model.num_customers + 1
    i=var.split('_')[1]
    s=var.split('_')[2]
    j=var.split('_')[3]
    t=var.split('_')[4]
    if interior_flag:
        # print('interior')
        if all([j==curr_i, t!=curr_s]):
            # return True -> invalid flow by condition (1)
            return True
        prev_i = ix_based_path[ix-1][0]
        prev_s = ix_based_path[ix-1][1]
        if all([j==curr_i, t==curr_s]) and any([i!=prev_i, s!=prev_s]):
            # return True -> invalid flow by condition (2)
            return True
    else:
        # if ix is exterior, and curr_i is depot, then only need to check that if j,t is not equal to next element in ix_based_path
        if curr_i=='0':
            print('something is wrong - should never get here.  No incoming variables to original depot')
            return False
        if curr_i==str(N):
            return False
        else: 
            if ix==0:                
                if all([j==curr_i, t!=curr_s]):
                    # return True -> invalid flow
                    return True
            if ix==len(ix_based_path)-1:
                if all([j==curr_i, t!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                prev_i = ix_based_path[ix-1][0]
                prev_s = ix_based_path[ix-1][1]
                if all([j==curr_i, t==curr_s]) and any([i!=prev_i, s!=prev_s]):
                    # return True -> invalid flow by condition (2)
                    return True
    # if none of the conditions for pruning are met, then return False
    return False

def check_invalid_flow_incoming_par(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N):
    i=var.split('_')[1]
    s=var.split('_')[2]
    j=var.split('_')[3]
    t=var.split('_')[4]
    if interior_flag:
        # print('interior')
        if all([j==curr_i, t!=curr_s]):
            # return True -> invalid flow by condition (1)
            return True
        prev_i = ix_based_path[ix-1][0]
        prev_s = ix_based_path[ix-1][1]
        if all([j==curr_i, t==curr_s]) and any([i!=prev_i, s!=prev_s]):
            # return True -> invalid flow by condition (2)
            return True
    else:
        # if ix is exterior, and curr_i is depot, then only need to check that if j,t is not equal to next element in ix_based_path
        if curr_i=='0':
            print('something is wrong - should never get here.  No incoming variables to original depot')
            return False
        if curr_i==str(N):
            return False
        else: 
            if ix==0:                
                if all([j==curr_i, t!=curr_s]):
                    # return True -> invalid flow
                    return True
            if ix==len(ix_based_path)-1:
                if all([j==curr_i, t!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                prev_i = ix_based_path[ix-1][0]
                prev_s = ix_based_path[ix-1][1]
                if all([j==curr_i, t==curr_s]) and any([i!=prev_i, s!=prev_s]):
                    # return True -> invalid flow by condition (2)
                    return True
    # if none of the conditions for pruning are met, then return False
    return False

def remove_constr_cover_customers_in_path(cqm_model, i):
    try:
        cqm_model.remove_constraint('cover_customers_'+str(i), cascade=True)
    except: 
        pass
    return cqm_model

def remove_flow_constraints(curr_i, curr_s, ix, var, ix_based_path, cqm_model, concatenate_at_start, concatenate_at_end, new_path):
    if concatenate_at_start:
        exterior_indices = [0]
    if concatenate_at_end:
        exterior_indices = [len(ix_based_path)-1]
    if new_path:
        exterior_indices = [0,len(ix_based_path)-1]
    # only remove if ix is interior
    if ix not in exterior_indices:
        i=var.split('_')[1]
        s=var.split('_')[2]
        if curr_i==i:
            constr_label = 'constr_flow_i='+str(i)+'_s_ix='+str(s)
            try:
                cqm_model.remove_constraint(constr_label, cascade=True)
            except:
                pass
    else:
        return

def prune_vars_and_constraints_eff(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path, mpi_flag=False, filter_flag=False):
    if mpi_flag:
        cqm_model, rank = prune_vars_and_constraints_parallel(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path)
        if rank==0:
            return cqm_model
    else:
        print('pruning is hopefully more efficient in the library code')
        # deal with path variables
        ix_based_path = new_path_obj.path
        N = cqm_model.num_customers + 1
        # ix_based_path = [('0','0'), ('1','2')]
        if filter_flag:
            # filter variables down to ONLY those which involve customers along the path 
            customers = [atuple[0] for atuple in ix_based_path]
            variables = list(filter(lambda var: any([var.split('_')[1] in customers, var.split('_')[3] in customers]), cqm_model.variables))
        else:
            variables = list(cqm_model.variables)
        for ix, (i,s) in enumerate(ix_based_path):
            curr_i = i
            curr_s = s
            cqm_model = remove_constr_cover_customers_in_path(cqm_model, i)          
            for var in variables:            
                ### remove constraints first because they cascade
                remove_flow_constraints(curr_i, curr_s, ix, var, ix_based_path, cqm_model, concatenate_at_start, concatenate_at_end, new_path)
                if check_outgoing(curr_i, curr_s, ix, var, ix_based_path, cqm_model):
                    # if variable was already fixed for some reason - no need to check the others, so might as well continue
                    continue
                if check_incoming(curr_i, curr_s, ix, var, ix_based_path, cqm_model):
                    # if variable was already fixed for some reason - no need to check the others, so might as well continue
                    continue
                if check_path_variable(cqm_model, var, ix, ix_based_path):
                    continue
        return cqm_model

def divide_list_into_chunks(lst, num_chunks):
    avg_chunk_size = len(lst) // num_chunks
    remainder = len(lst) % num_chunks

    chunks = []
    start = 0
    for i in range(num_chunks):
        chunk_size = avg_chunk_size + 1 if i < remainder else avg_chunk_size
        chunks.append(lst[start:start + chunk_size])
        start += chunk_size

    return chunks

def prune_vars_and_constraints_parallel(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path):
    from mpi4py import MPI
    comm  = MPI.COMM_WORLD
    size = comm.Get_size()
    rank = comm.Get_rank()

    ix_based_path = new_path_obj.path
    N = cqm_model.num_customers + 1
    # ix_based_path = [('0','0'), ('1','2')]
    
    send_data = None
    if rank == 0:
        send_data = divide_list_into_chunks(cqm_model.variables, size)
        print('we will be scattering:', send_data)

    recv_data = comm.scatter(send_data, root=0)

    # broadcast ix_based_path to all processes
    # ix_based_path = comm.bcast(ix_based_path, root=0)
    # print('Rank: ',rank,', ix_based_path: ' , ix_based_path)
    block = recv_data
    data = process_variable_block(ix_based_path, block, N)
    newData = comm.gather(data, root=0)
    if rank==0:
        cqm_model.fix_variables(dict(newData[0]))
        print('master has new set of active variables: \n:')
        print(cqm_model.variables)
        return cqm_model, rank
    return None, rank


def process_variable_block(ix_based_path, block, N):
    var_value_tuples_block = []
    for ix, (i,s) in enumerate(ix_based_path):
        curr_i = i
        curr_s = s
        # cqm_model = remove_constr_cover_customers_in_path(cqm_model, i)          
        for var in block:            
            ### remove constraints first because they cascade
            # remove_flow_constraints(curr_i, curr_s, ix, var, ix_based_path, cqm_model, concatenate_at_start, concatenate_at_end, new_path)
            if check_outgoing_par(curr_i, curr_s, ix, var, ix_based_path, N):
                var_value_tuples_block.append((var, 0))
            if check_incoming_par(curr_i, curr_s, ix, var, ix_based_path, N):
                var_value_tuples_block.append((var, 0))
            if check_path_variable_par(var, ix, ix_based_path):
                # path variables are the only ones we fix to 1
                var_value_tuples_block.append((var, 1))
    return var_value_tuples_block

def update_paths_and_cqm_model(cqm_model, final_path_objects, new_path_obj, filter_flag=False):
    # edge case
    new_final_path_objects = []
    if final_path_objects==[]:
        cqm_model = prune_vars_and_constraints_eff(cqm_model, new_path_obj, concatenate_at_start=False, concatenate_at_end=False, new_path=True)
        final_path_objects=[new_path_obj]
    # concatenate_at_start = True IFF final_path_obj.end == new_path_obj.start
    # concatenate_at_end = True IFF final_path_obj.start == new_path_obj.end
    else:
        absorbed_flag=False
        for final_path_obj in final_path_objects:
            if final_path_obj.start == new_path_obj.end:
                concatenate_at_start=True
                concatenate_at_end=False
                new_path=False
                cqm_model = prune_vars_and_constraints_eff(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path, filter_flag=False)
                final_path_obj = update_path_object(final_path_obj, new_path_obj, concatenate_at_start, concatenate_at_end)
                absorbed_flag=True
                break
            elif final_path_obj.end == new_path_obj.start:
                concatenate_at_start=False
                concatenate_at_end=True
                new_path=False
                cqm_model = prune_vars_and_constraints_eff(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path, filter_flag=False)
                final_path_obj = update_path_object(final_path_obj, new_path_obj, concatenate_at_start, concatenate_at_end)
                absorbed_flag=True
                break
        if not absorbed_flag:
            concatenate_at_start = False
            concatenate_at_end = False
            new_path = True
            cqm_model = prune_vars_and_constraints_eff(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path, filter_flag=False)
            new_final_path_objects.append(new_path_obj)
    return cqm_model, final_path_objects, new_final_path_objects

def update_path_object(final_path_object, new_path_object, concatenate_at_start, concatenate_at_end):
    if concatenate_at_start:
        final_path_object.path = new_path_object.path[:-1] + final_path_object.path
        final_path_object.start = new_path_object.start
    elif concatenate_at_end:
        final_path_object.path = final_path_object.path + new_path_object.path[1:]
        final_path_object.end = new_path_object.end
    return final_path_object

def check_stopping_conditions(cqm_model):
    if len(cqm_model.variables)==0:
        return True
    return False

def get_multiple_longest_paths(cqm_model, G):
    paths = []
    STOP = False
    while not STOP:                                                                                      
        longest_path = nx.dag_longest_path(G)
        if len(longest_path)==0:
            break
        G = prune_customers_and_arcs(G, longest_path, cqm_model)
        paths.append(longest_path)
        STOP = check_no_edges_left(G)                                                                    
    return paths
    
def check_no_edges_left(G):
    if len(G.edges)==0:
        return True
    else: 
        return False
    
def is_customer(i, cqm_model):                                                                           
    # e.g. node = '1_3' 
    # if int(node.split('_')[0]) in range(1, cqm_model.num_customers + 2):                               
    if int(i) in range(1, cqm_model.num_customers + 1):                             
        return True 
    else:
        return False 
        
def get_paths(cqm_model, sampleset, multiple_paths=False, top_k_best_paths=False, threshold=None):
    print('threshold is ', threshold)
    if threshold!=None:
        sample = get_threshold_sample(sampleset, threshold)
    else:
        print('threshold = None, using only first sample')
        sample = sampleset.first.sample
    polytree = get_polytree(sample)
    if multiple_paths:
        print('getting multiple paths')
        paths = get_multiple_longest_paths(cqm_model, polytree)
    elif top_k_best_paths:
        print('getting top_k_best_paths')
        paths = get_top_k_best_paths(cqm_model, polytree, k=2)
    else:
        print('getting only longest path')
        paths = get_longest_paths(polytree)
    return paths

def get_ix_based_path(longest_paths):
    # E.g. longest_paths = [('0_0', '1_2'), ('1_2', '3_3')]
    ix_based_path = []
    for atuple in longest_paths:
        new_tuple = tuple(atuple[0].split('_'))
        ix_based_path.append(new_tuple)
    ix_based_path.append(tuple(longest_paths[-1][-1].split('_')))
    return ix_based_path

def get_cqm(time_table, distance_matrix):
    start_time_setup = time.time()
    cqm_model = utils.setup_model_arc_based_dwave_cqm(time_table, distance_matrix)
    print('time to setup only:', time.time() - start_time_setup)

    start_time_gen_constr = time.time()
    cqm_model = gen_constr.generate_constraints(cqm_model)
    print('time to gen_constr only:', time.time() - start_time_gen_constr)

    cqm_model = gen_obj.generate_objective(cqm_model)
    return cqm_model

def prune_customers_and_arcs(G, longest_path, cqm_model):
    print('longest_path is ', longest_path)
    ix_based_path = get_ix_based_path(longest_path)
    for ix,(i,s) in enumerate(ix_based_path):                                                            
        # E.g. (i,s) ('3','2')
        # for a customer to be "visited", 
        if is_customer(i, cqm_model):                                                                    
            # exterior                                                                                   
            if ix==0:
                nodes_list = list(filter(lambda node: node[0].split('_')[0]==str(i), G.nodes))           
                G.remove_nodes_from(nodes_list)                                                          
            elif ix==int(len(ix_based_path)-1):      
                nodes_list = list(filter(lambda node: node[1].split('_')[0]==str(i), G.nodes))           
                G.remove_nodes_from(nodes_list)                                                          
            # interior                                                                                   
            else:
                nodes_list = list(filter(lambda node: any([node[0].split('_')[0]==str(i),node[1].split('_')[0]==str(i)]), G.nodes))
                G.remove_nodes_from(nodes_list)
    return G                                                                                             

def get_top_k_best_paths(cqm_model, G, k=2):                                                 
    paths = []
    if check_no_edges_left(G):
        if len(G.nodes)!=0:
            return [[node] for node in G.nodes]
        else:
            return [paths]
    STOP = False
    for _ in range(k):                                                                                      
        new_path = get_best_path(cqm_model, G)                                                                             
        G = prune_customers_and_arcs(G, new_path, cqm_model)                              
        paths.append(new_path)                                       
        
        # if no edges left, before we reach "k", then terminate early
        STOP = check_no_edges_left(G)
        if STOP:
            break
    return paths                    

def get_best_path(cqm_model, polytree):
    paths_sorted = get_all_path_info(cqm_model, polytree)
    paths_only = [path[0] for path in paths_sorted]
    return paths_only[0]

def get_all_path_info(cqm_model, G):
    # G = nx.DiGraph([(0, 1), (2, 1), (1, 3), (1, 4)])
    roots = (v for v, d in G.in_degree() if d == 0)
    leaves = [v for v, d in G.out_degree() if d == 0]
    all_paths = []
    all_paths_objective_tuples = []
    for k,root in enumerate(roots):
        paths_gen = nx.all_simple_paths(G, source=root, target=leaves)
        paths = list(paths_gen)
        paths_objective_tuples_gen = get_path_objective_tuples(cqm_model, paths)
        paths_objective_tuples = list(paths_objective_tuples_gen)
        all_paths.extend(paths)
        all_paths_objective_tuples.extend(paths_objective_tuples)
    paths_sorted = sorted(all_paths_objective_tuples, key=lambda atuple: atuple[1], reverse=True)    
    return paths_sorted

def get_objective(cqm_model, path):
    # injecting code to remove depots (comment out this code chunk if you want to include the depots)
    path = get_ix_based_path(path)
    N = cqm_model.num_customers + 1
    # path = list(filter(lambda atuple: int(atuple[0]) not in [0, N], ix_based_path))
    num_customers = len([1 for atuple in path if int(atuple[0]) not in [0, N]])
    # rest of the code should be the same

    first = path[0]
    last = path[-1]
    s_1 = first[1]
    if last[0]==N:
        s_2 = cqm_model.num_time_values - 1
    else:
        s_2 = last[1]
    timesteps = int(s_2) - int(s_1) + 1
    num_customers=len(path)
    objective = float(num_customers)/float(timesteps)
    return objective

def get_path_objective_tuples(cqm_model, paths):
    objectives = []
    for path in paths:
        objective = get_objective(cqm_model, path)
        objectives.append(objective)
    return zip(paths,objectives)

def get_uncertainty(sampleset):
    num_vars = len(sampleset.first.sample)
    num_samples = len(sampleset)
    totals_array = np.zeros((1,num_vars))
    for ix,item in enumerate(sampleset.data()):
        spin_vals = [2*x-1 for x in item.sample.values()]
        totals_array += spin_vals
    return totals_array/float(num_samples)

def get_indices_above_threshold(normalized_totals, threshold=None):
    num_vars = np.shape(normalized_totals)[1]
    if threshold==None:
        print('threshold is being set to default value of 0.5')
        threshold = 0.5
        k=int(num_vars*threshold)
    else:
        print('threshold is ', threshold)
        k=int(num_vars*threshold)
    print('getting top k = ', k, ' variables')
    vals_arr = np.reshape(normalized_totals, (num_vars,))
    max_indices = vals_arr.argsort()[-k:][::-1]
    return max_indices

def select_vars(sampleset, threshold=None):
    normalized_totals = get_uncertainty(sampleset)
    max_indices = get_indices_above_threshold(normalized_totals, threshold=threshold)
    # vars=list(sampleset.first.sample.keys())
    # vars_to_fix = [ vars[i] for i in max_indices ]
    return max_indices

def get_sample(max_indices, num_vars):
    # max_indices
    col  = np.array(max_indices)
    row  = np.array([0]*len(max_indices))
    data = np.array([1]*len(max_indices))
    return coo_array((data, (row,col)), shape=(1,num_vars)).toarray()

def get_threshold_sample(sampleset, threshold=None):
    max_indices = select_vars(sampleset, threshold=threshold)
    num_vars = len(sampleset.first.sample)
    sample = get_sample(max_indices, num_vars)
    values=[val for val in np.reshape(sample, (len(list(sampleset.first.sample))))]
    keys=list(sampleset.first.sample.keys())
    final_sample=dict(zip(keys,values))
    return final_sample

def check_complete_solution(cqm_model, new_paths):
    # If 1) all customers covered, 2) all paths start/end at original/final depot
    # THEN complete_solution = True
    # check if all customers covered
    uncovered_customers = list(range(1, cqm_model.num_customers+1))
    final_depot = cqm_model.num_customers + 1
    start_at_depot_flag = True
    end_at_depot_flag = True
    for new_path in new_paths:
        new_path = get_ix_based_path(new_path)
        # if we already know one of the paths doesn't start at original depot ---> return False
        if new_path[0][0]!='0':
            print('doesn\'t start at original depot ---> return False')
            return False
        # if we already know one of the paths doesn't end at final depot ---> return False
        if new_path[-1][0] != str(final_depot):
            print('doesn\'t end at final depot ---> return False')
            return False
        for (i,s) in new_path:
            if i in ['0',str(cqm_model.num_customers+1)]:
                continue
            try:
                uncovered_customers.remove(int(i))
            except:
                pass

    # if some customers not covered, return False
    if uncovered_customers!=[]:
        print('uncovered_customers is ', uncovered_customers, '---> return False')
        return False
    else:
        return True

def get_final_path_objects(new_paths):
    final_path_objects = []
    for path in new_paths:
        new_path_obj=Path(path[0], path[-1])
        new_path_obj.path = path
        final_path_objects.append(new_path_obj)
    return final_path_objects
 
def get_num_physical_qubits(bqm):
    sampler = DWaveSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')    
    # Wrap the sampler with EmbeddingComposite to handle the embedding process automatically
    composite_sampler = EmbeddingComposite(sampler)
    
    # Submit the problem and get the response
    try:
        response = composite_sampler.sample(bqm, return_embedding=True)
    except:
        response='None'
   
    if response=='None':
        print('no embedding found -> returning Nones')
        return 'None', 'None'
    embedding_response = response.info['embedding_context']['embedding']
    # Count the number of physical qubits
    num_physical_qubits = 0
    for k,v in embedding_response.items():
        num_physical_qubits = num_physical_qubits + len(embedding_response[k])

    return num_physical_qubits, embedding_response

def get_best_embedding(bqm):
    all_num_physical_qubits = []
    min_num_physical_qubits = float('inf')
    start_time = time.time()
    for k in range(10):
        num_physical_qubits, embedding_response = get_num_physical_qubits(bqm)
        if embedding_response=='None':
            continue
        all_num_physical_qubits.append(num_physical_qubits)
        if num_physical_qubits < min_num_physical_qubits:
            min_num_physical_qubits =  num_physical_qubits
            best_embedding_response = embedding_response
    if all_num_physical_qubits==[]:
        print('None of the 10 trials yielded a valid embedding')
        best_embedding_response='None'
        
    total_time = time.time() - start_time
    avg_time = total_time/10.0
    print('the best embedding response used ', min_num_physical_qubits, ' physical qubits')
    print('and the list of numbers of physical qubits is ', all_num_physical_qubits)
    return best_embedding_response, avg_time

def get_sample_using_best_embedding_response(bqm, best_embedding_response):
    # Get the hardware graph
    sampler = DWaveSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')
    target_edges = sampler.edgelist
    target_edges_dict = dict(target_edges)
    
    # ==== Embed the logical problem onto the physical qubits ====
    # h and J: describe the QUBO we wish to embed
    # embedding_response: describes the embedding we wish to use
    # target_edges_dict: describes the hardware (the QPU) we wish to embed it on
    # h_embedded, J_embedded are the embeddings given the above requirements.
    h = bqm.linear
    J = bqm.quadratic

    h_embedded, J_embedded = embed_ising(h, J, best_embedding_response, target_edges_dict)

    # Sample the embedded problem on the D-Wave system
    response = sampler.sample_ising(h_embedded, J_embedded)
    print("Raw response: \n", response)
    
    # The response is in terms of the *physical qubits*, but we want to get it in 
    # terms of the logical qubits.  So we need to "unembed" the response.

    # Unembed the solution
    logical_sampleset = unembed_sampleset(
        response, best_embedding_response, source_bqm=bqm, chain_break_method=majority_vote
    )

    print('\nlogical sampleset is \n', logical_sampleset)
    return logical_sampleset

def get_logical_sampleset(bqm):
    best_embedding_response, avg_embedding_time = get_best_embedding(bqm)
    if best_embedding_response=='None' and avg_embedding_time=='None':
        return 'None', 'None'
    logical_sampleset = get_sample_using_best_embedding_response(bqm, best_embedding_response)
    return logical_sampleset, avg_embedding_time
