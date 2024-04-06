import pyomo
import dimod 
import pyomo.environ as pe
import pandas as pd
import numpy as np
from pyqubo import Array, Placeholder, Constraint
import networkx as nx
import solve_greedy_cqm


from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np
import networkx as nx
# my files
import utils    
import generate_constraints_arc_based_dwave_pruned_cqm as gen_constr
import generate_objective_arc_based_dwave_pruned_cqm as gen_obj
from solve_greedy_cqm import get_multiple_longest_paths, get_cqm, get_polytree, get_paths, get_ix_based_path, Path 
import time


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


#### In parallel
def prune_vars_and_constraints_parallel(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path, rank, size):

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
        
#    cqm_model.fix_variables(dict(zip(newData)))
#    return cqm_model
    return newData


def process_variable_block(ix_based_path, block, N):
    var_value_tuples_block = []
    for ix, (i,s) in enumerate(ix_based_path):
        curr_i = i
        curr_s = s
        # cqm_model = remove_constr_cover_customers_in_path(cqm_model, i)          
        for var in block:            
            ### remove constraints first because they cascade
            # remove_flow_constraints(curr_i, curr_s, ix, var, ix_based_path, cqm_model, concatenate_at_start, concatenate_at_end, new_path)
            if check_outgoing(curr_i, curr_s, ix, var, ix_based_path, N):
                var_value_tuples_block.append((var,0))
            if check_incoming(curr_i, curr_s, ix, var, ix_based_path, N):
                var_value_tuples_block.append((var,0))
            if check_path_variable(var, ix, ix_based_path):
                # path variables are the only ones we fix to 1
                var_value_tuples_block.append((var,1))
    return var_value_tuples_block


def check_path_variable(var, ix, ix_based_path):
    if ix==len(ix_based_path)-1:
        return False
    else:
        i_s='_'.join(ix_based_path[ix])
        j_t='_'.join(ix_based_path[ix+1])
        var_string = 'x_'+i_s+'_'+j_t
        if var_string==var:
            return True

def check_outgoing(curr_i, curr_s, ix, var, ix_based_path, N):
    # no such thing as variables outgoing from the final depot, so return False
    if curr_i == str(N):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_outgoing(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N)
    if invalid_flow:
        return True
    return False

def get_interior_flag(ix, ix_based_path):
    if ix in [0,len(ix_based_path)-1]:                                                                               
        return False
    else:
        return True

def check_invalid_flow_outgoing(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N):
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

def check_incoming(curr_i, curr_s, ix, var, ix_based_path, N):
    # no such thing as variables incoming into original depot, so return False
    if curr_i == str(0):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_incoming(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N)
    if invalid_flow:
        return True
    return False

def check_invalid_flow_incoming(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N):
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

# # test process_block
# ix_based_path = [('0','0'),('1','1'),('3','2')]
# block = cqm_model.variables
# N = cqm_model.num_customers + 1 
# var_value_tuples_block = process_variable_block(ix_based_path, block, N)

time_table = pd.DataFrame({'e_i': [0, 1, 4.5,  0],
             'l_i': [np.inf, 1.5, 5, np.inf],
             'type': [[1,1], [1,1], [1,0], [1,1]],
             's_i': [0, 1, 1, 0]})
# time_table=time_table.drop([0,4])
distance_matrix = np.array([[0,1,3,0], [1,0,1,2], [3,1,0,1], [0,2,1,0]])

# get graph
cqm_model = get_cqm(time_table, distance_matrix)

# prune_vars_and_constraints_parallel
new_path_obj = solve_greedy_cqm.Path(('0','0'),('3','2'))
new_path_obj.path = [('0','0'),('1','1'),('3','2')]
concatenate_at_start = False
concatenate_at_end = False
new_path = True

from mpi4py import MPI
comm  = MPI.COMM_WORLD
size = comm.Get_size()
rank = comm.Get_rank()

# cqm_model = prune_vars_and_constraints_parallel(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path, rank, size)
newData = prune_vars_and_constraints_parallel(cqm_model, new_path_obj, concatenate_at_start, concatenate_at_end, new_path, rank, size)
if rank == 0:
    final_list=[]
    for alist in newData:
        final_list.extend(alist)

    print('master:',final_list)
