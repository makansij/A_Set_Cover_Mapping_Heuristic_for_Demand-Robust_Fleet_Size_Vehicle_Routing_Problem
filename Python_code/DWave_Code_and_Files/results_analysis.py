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

    args = parser.parse_args()
    examples_list_file_name = args.examples_list
    out_file_name = args.out_file_name
    solution_method = args.solution_method
    if solution_method not in ['', 'milp', 'drwsc', 'drwsc_dwave', 'annealing', 'cust_insertion']:
        raise ValueError('solution method must be either [\'\', milp, drwsc, drwsc_dwave, , annealing, cust_insertion]')
    if solution_method=='':
        solution_method_list = ['milp', 'drwsc', 'drwsc_dwave']
    else:
        solution_method_list = [solution_method]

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
        # ======= get results for drwsc =======
        if 'drwsc' in solution_method_list:
            solution_method = 'drwsc'
            drwsc_jobs_list = []
            for drwsc_params in itertools.product(*drwsc_params_list):
                phi, rho = drwsc_params
    
                example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result' +  '.pickle'
                try:
                  result_drwsc = main_sequential.load_model_and_results(example_string, solution_method, phi=phi, rho=rho, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)
                  print('\nloading model and result for example ', example_file_name, ' for solution method ', solution_method, ' SUCCEEDED!')
                  drwsc_objective_val = result_drwsc.objective_val
                  drwsc_time = result_drwsc.time
                  print('objective is ', drwsc_objective_val)
                  print('time is ', drwsc_time)
                except:
                  print('loading model and result for example ', example_file_name, ' for solution method ', solution_method, ' failed, inserting None')
                  drwsc_time = 'None'
                  drwsc_objective_val = 'None'
    
                try:
                  job_ID_file_name = example_string + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_jobID' +  '.pickle'
                  with open(job_ID_file_name, 'rb') as f:
                    jobID = cloudpickle.load(f)
                  print('jobID is ', jobID)
                except:
                  print('loading job ID failed')
    
                ### create lines of results
                TW_tightness = min_wait_time - min_window_duration
                # report the objective values, and solution times.
                if phi==None:
                  phi=1.0
                if rho==None:
                  rho=0.5        
   
                time = drwsc_time 
                results_line = [str(item) for item in [num_customers, max_num_entries, num_scenarios, num_types, prob_compat, TW_tightness, i, solomon, solution_method,  phi, rho,  timelimit, mipfocus, mipgap, milp_lower_bound, milp_upper_bound, maxTimeLimit, drwsc_objective_val, time]]
                results_lines.append(results_line)
       
        # ======= get results for drwsc_dwave =======
        if 'drwsc_dwave' in solution_method_list:
            solution_method = 'drwsc_dwave'
            drwsc_jobs_list = []
            for drwsc_params in itertools.product(*drwsc_params_list):
                phi, rho = drwsc_params
    
                example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result' +  '.pickle'
                try:
                  result_drwsc = main_sequential.load_model_and_results(example_string, solution_method, phi=phi, rho=rho, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)
                  print('\nloading model and result for example ', example_file_name, ' for solution method ', solution_method, ' SUCCEEDED!')
                  drwsc_objective_val = result_drwsc.objective_val
                  drwsc_time = result_drwsc.time
                  print('objective is ', drwsc_objective_val)
                  print('time is ', drwsc_time)
                except:
                  print('loading model and result for example ', example_file_name, ' for solution method ', solution_method, ' failed, inserting None')
                  drwsc_time = 'None'
                  drwsc_objective_val = 'None'
    
                try:
                  job_ID_file_name = example_string + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_jobID' +  '.pickle'
                  with open(job_ID_file_name, 'rb') as f:
                    jobID = cloudpickle.load(f)
                  print('jobID is ', jobID)
                except:
                  print('loading job ID failed')
    
                ### create lines of results
                TW_tightness = min_wait_time - min_window_duration
                # report the objective values, and solution times.
                if phi==None:
                  phi=1.0
                if rho==None:
                  rho=0.5        

                time = drwsc_time    
                results_line = [str(item) for item in [num_customers, max_num_entries, num_scenarios, num_types, prob_compat, TW_tightness, i, solomon, solution_method,  phi, rho,  timelimit, mipfocus, mipgap, milp_lower_bound, milp_upper_bound, maxTimeLimit, drwsc_objective_val, time]]
                results_lines.append(results_line)
       
        # ====== get results for milp =======
        if 'milp' in solution_method_list:
            solution_method = 'milp'
            phi, rho, drwsc_time, drwsc_objective_val = [None]*4 
            for milp_params in itertools.product(*milp_params_list):
                timelimit, mipfocus, mipgap = milp_params
                if 'num_customers=50' in str(example_string):
                    timelimit=3600
         
                example_file_name = example_string  +'_timelimit='+str(int(timelimit)) +  '_mipfocus='+str(int(mipfocus))+ '_mipgap='+str(mipgap) +  '_' + solution_method + '_result' +  '.pickle'
                try: 
                  result_milp = main_sequential.load_model_and_results(example_string, solution_method, phi=phi, rho=rho, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)
                  print('loading model and result for example ', example_file_name, ' for solution method ', solution_method, ' SUCCEEDED!')
                  milp_time = result_milp['Solver'][0]['Time']
                  maxTimeLimit=False
                  if result_milp['Solver'][0]['Termination condition']=='maxTimeLimit':
                      maxTimeLimit = True
                  milp_lower_bound = result_milp['Problem'][0]['Lower bound']
                  milp_upper_bound = result_milp['Problem'][0]['Upper bound']
                  print('milp_lower_bound is ', milp_lower_bound)
                  print('milp_upper_bound is ', milp_upper_bound)
                  print('time is ', milp_time)
                except:
                  print('loading model and result for example ', example_file_name, ' for solution method ', solution_method, ' failed, inserting None')
                  milp_time = 'None'
                  maxTimeLimit='None'
                  milp_lower_bound = 'None'
                  milp_upper_bound = 'None'
        
                try:
                  job_ID_file_name = example_string  + '_timelimit='+str(int(timelimit))+  '_mipfocus='+str(int(mipfocus))+ '_mipgap='+str(mipgap) + '_' + solution_method + '_jobID' +  '.pickle'
                  with open(job_ID_file_name, 'rb') as f:
                    jobID = cloudpickle.load(f)
                  print('jobID is ', jobID)
                except:
                  print('loading job ID failed')
        
                ### create lines of results
                TW_tightness = min_wait_time - min_window_duration

                time = milp_time
                results_line = [str(item) for item in [num_customers, max_num_entries, num_scenarios, num_types, prob_compat, TW_tightness, i, solomon, solution_method,  phi, rho,  timelimit, mipfocus, mipgap, milp_lower_bound, milp_upper_bound, maxTimeLimit, drwsc_objective_val, time]]
                results_lines.append(results_line)

def func(astring):
    if '.' not in astring:
        return astring
    elif len(astring) > 5:
        return astring[:5]
    else:
        return astring

results_lines_cleaned = [['num_customers','max_num_entries','num_scenarios','num_types','prob_compat','TW_tightness','i', 'solomon', 'solution_method','phi','rho','timelimit', 'mipfocus','mipgap','milp_lower_bound','milp_upper_bound','maxTimeLimit','drwsc_objective_val','time']]
results_lines_cleaned = results_lines_cleaned + [[func(astring) for astring in line] for line in results_lines]

if os.path.isfile(out_file_name):
    os.remove(out_file_name)
with open(out_file_name, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerows(results_lines_cleaned)

