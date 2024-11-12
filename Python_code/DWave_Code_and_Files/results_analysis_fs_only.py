import cloudpickle
import time
import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import csv
import argparse
import networkx as nx
import itertools
import pyomo
import pandas as pd
import os

# my files
import utils
import generate_constraints_milp_DRFSMARPTWCC as gen_constr
import generate_objective_milp_DRFSMARPTWCC as gen_obj
import generate_routes as gen_routes
import solve_milp
import build_sets
import solve_demand_robust_weighted_set_cover as solve_drwsc
import main_sequential

# max_wait_time is the maximum amount of time that, after leaving the depot at time 0, and traveling directly to a customer, an agent can wait before servicing that customer.
results_milp_dict = {}
results_drwsc_dict = {}
results_lines = []
# dummy comment
#for size_of_problem in size_of_problem_tuples:
#    for compat_tuple in compatibility_tuples:
#        for time_window_tuple in time_window_tuples:

if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 results_analysis.py  --examples_list <examples_list>'
    parser = argparse.ArgumentParser(description='solve example given')
    parser.add_argument('--examples_list', type=str, default='', help='what examples_list? ')
    parser.add_argument('--out_file_name', type=str, default='results_lines.csv', help='what should the output csv be called? ')
    parser.add_argument('--solution_method', type=str, default='', help='which solution method ')
    parser.add_argument('--sampler', type=str, default='LeapHybridSampler', help='which sampler?')
    parser.add_argument('--penalty', type=float, default=None, help='what value for penalty? ')
    parser.add_argument('--model_type', type=str, default='BQM', help='what model type? ')
    parser.add_argument('--find_feasible', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--multiple_paths', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--threshold', type=float, default=None, help='what value for the threshold to use?')
    parser.add_argument('--mpi_flag', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--filter_flag', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--annealing_pause', action=argparse.BooleanOptionalAction, default=False)

    args = parser.parse_args()
    examples_list_file_name = args.examples_list
    out_file_name = args.out_file_name
    solution_method = args.solution_method
    sampler = args.sampler
    penalty = args.penalty
    model_type = args.model_type
    find_feasible = args.find_feasible
    multiple_paths = args.multiple_paths
    threshold = args.threshold
    mpi_flag = args.mpi_flag
    filter_flag = args.filter_flag
    annealing_pause = args.annealing_pause

    if solution_method not in ['cust_insertion','arc_based','arc_based_milp', 'milp', 'greedy']:
        raise ValueError('solution method must be either cust_insertion, arc_based or milp')

    # removing the new line characters
    with open(examples_list_file_name) as f:
        lines = [line.rstrip() for line in f]
    # line sample:  "example_a=1_b=20_num_customers=5_max_num_entries=5_num_scenarios=1_num_agents=5_num_types=2_prob_compat=0.1_max_wait_time=10_min_wait_time=2_min_window_duration=1_i=2_milp_result_mipfocus=0_mipgap=0.0_timelimit=600.0.pickle"

    # drwsc params
    phi_vals=[1.0]
    rho_vals=[0.5]
    drwsc_params_list = [phi_vals] + [rho_vals] 

    ## milp params
    timelimit_vals=[600]
    mipfocus_vals=[0]
    mipgap_vals=[0.0]
    milp_params_list = [timelimit_vals] + [mipfocus_vals] + [mipgap_vals]

    string_list = ['a', 'b', 'num_customers', 'max_num_entries', 'num_scenarios', 'num_agents', 'num_types', 'prob_compat', 'max_wait_time', 'min_wait_time', 'min_window_duration', 'i', 'solomon']
    for example_string in lines: 
        if '.pickle' ==example_string[-7:]:
           example_string=example_string[:-7]
        total_var = ''
        for elt in example_string.split('_')[1:]:
            if '=' in elt:
                var, val = elt.split('=')
                if total_var=='':
                    total_var = total_var + var
                else:
                    total_var = total_var + '_'+ var
                if total_var=='solomon':
                  eval_string = total_var+'=\''+val+'\''
                else:
                  eval_string = total_var+'='+val
                exec(eval_string)
                total_var = ''
            else:
                if total_var=='':
                    total_var = total_var + str(elt)
                else:
                    total_var = total_var + '_'+ str(elt)

        milp_time, timelimit, mipfocus, mipgap, milp_lower_bound, milp_upper_bound, maxTimeLimit = [None]*7
        example_file_name = example_string + '.pickle'
        try:
          print('example_string is ', example_string)
          print('find_feasible is ', find_feasible)
          result = main_sequential.load_model_and_results_fs_only(example_string, solution_method, sampler=sampler, penalty=penalty, model_type=model_type, find_feasible=find_feasible, multiple_paths=multiple_paths, threshold=threshold, mpi_flag=mpi_flag, filter_flag=filter_flag, annealing_pause=annealing_pause)
          print('\nloading model and result for example ', example_file_name, ' for solution method ', solution_method, ' SUCCEEDED!')
          objective_val = result.objective_val
          data = result.data
          elapsed_time = result.time
          if solution_method=='cust_insertion':
            num_violated='0'
          if solution_method=='arc_based_milp':
            num_violated = '0'
          if solution_method=='arc_based':
            num_violated = data[1]
          if solution_method=='greedy':
            num_violated = '0'
          if solution_method=='milp':
            num_violated = '0'
          objective_val = result.objective_val
          print('objective is ', objective_val)
          print('time is ', elapsed_time)
        except:
          print('loading model and result for example ', example_file_name, ' for solution method ', solution_method, ' failed, inserting None')
          elapsed_time = 'None'
          objective_val = 'None'
          num_violated = 'None'
          time_to_solution = 'None'
    
        #try:
        #  job_ID_file_name = example_string + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_jobID' +  '.pickle'
        #  with open(job_ID_file_name, 'rb') as f:
        #    jobID = cloudpickle.load(f)
        #  print('jobID is ', jobID)
        #except:
        #  print('loading job ID failed')
    
        results_line = [str(item) for item in [num_customers,solution_method,model_type,sampler,penalty,num_violated,objective_val,elapsed_time]]
        results_lines.append(results_line)
       
def func(astring):
    if '.' not in astring:
        return astring
    elif len(astring) > 5:
        return astring[:5]
    else:
        return astring

results_lines_cleaned = [['num_customers','solution_method','model_type','sampler','penalty','num_violated','objective_val','elapsed_time']]
results_lines_cleaned = results_lines_cleaned + [[func(astring) for astring in line] for line in results_lines]

if os.path.isfile(out_file_name):
    os.remove(out_file_name)
with open(out_file_name, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerows(results_lines_cleaned)

