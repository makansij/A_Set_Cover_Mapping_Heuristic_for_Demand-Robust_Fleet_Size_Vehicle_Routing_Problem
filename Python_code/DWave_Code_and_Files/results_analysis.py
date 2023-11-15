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
#for size_of_problem in size_of_problem_tuples:
#    for compat_tuple in compatibility_tuples:
#        for time_window_tuple in time_window_tuples:

if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 results_analysis.py  --examples_list <examples_list>'
    parser = argparse.ArgumentParser(description='solve example given')
    parser.add_argument('--examples_list', type=str, default='', help='what examples_list? ')
    parser.add_argument('--out_file_name', type=str, default='results_lines.csv', help='what should the output csv be called? ')

    args = parser.parse_args()
    examples_list_file_name = args.examples_list
    out_file_name = args.out_file_name

    phi_vals=[1.0]
    rho_vals=[0.5]
    timelimit_vals=[600]
    mipfocus_vals=[1]
    mipgap_vals=[0.1]
    #mipfocus_vals=[0, 1, 3]
    #mipgap_vals=[0, 0.01, 0.1]
    params_list = [phi_vals] + [rho_vals] + [timelimit_vals] + [mipfocus_vals] + [mipgap_vals]

    # removing the new line characters
    with open(examples_list_file_name) as f:
        lines = [line.rstrip() for line in f] 
    # line sample:  "example_a=1_b=20_num_customers=5_max_num_entries=5_num_scenarios=1_num_agents=5_num_types=2_prob_compat=0.1_max_wait_time=10_min_wait_time=2_min_window_duration=1_i=2_milp_result_mipfocus=0_mipgap=0.0_timelimit=600.0.pickle"
    for example_string in lines: 
        for params in itertools.product(*params_list):    
            phi, rho, timelimit, mipfocus, mipgap = params

            #num_customers, max_num_entries, num_scenarios, num_agents = size_of_problem
            #num_types, prob_compat = compat_tuple
            #max_wait_time, min_wait_time, min_window_duration = time_window_tuple
    
            ## check if model and results for example exist:
            #params = [str(item) for item in [a, b, num_customers, max_num_entries, num_scenarios, num_agents, num_types, prob_compat, max_wait_time, min_wait_time, min_window_duration]]
            string_list = ['a', 'b', 'num_customers', 'max_num_entries', 'num_scenarios', 'num_agents', 'num_types', 'prob_compat', 'max_wait_time', 'min_wait_time', 'min_window_duration', 'i']
    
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
                    eval_string = total_var+'='+val
                    exec(eval_string)
                    total_var = ''
                else:
                    if total_var=='':
                        total_var = total_var + str(elt)
                    else:
                        total_var = total_var + '_'+ str(elt)
        
            #param_settings = map(lambda atuple: atuple[0]+'='+atuple[1], zip(string_list, params))
            #param_string = '_'.join(param_settings)
            #example_string = 'example_' + param_string
            #results_milp_dict[param_string] = {}
            #results_drwsc_dict[param_string] = {}
    
      
            ### check MILP 
            solution_method = 'milp' 
            # model file name
            #example_model_file_name = example_string +  '_' + solution_method + '_model.pickle'
    
            #if not os.path.isfile(example_model_file_name):
            #    print('file ', example_model_file_name, ' does not exist, inserting "None" for objective and time....')
            #    milp_time = 'None'
            #    milp_objective_val = 'None'
            #    #results_milp_dict[param_string]['time'] = milp_time
            #    #results_milp_dict[param_string]['milp_objective_val'] = milp_objective_val
            import pdb
            pdb.set_trace()
            if all([phi==1.0, rho==0.5, timelimit==600, mipfocus==1, mipgap==0.1]):
              import pdb
              pdb.set_trace()
              result_milp = main_sequential.load_model_and_results(example_string, solution_method, phi=phi, rho=rho, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)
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
    
            ### check DRWSC 
            solution_method = 'drwsc'
            # model file name
            #example_model_file_name = example_string + '_' + solution_method + '_model' + '_phi='+str(phi)+'_rho='+str(rho)+ '.pickle'
    
            #if not os.path.isfile(example_model_file_name):
            #    print('file ', example_model_file_name, ' does not exist, inserting "None" for objective and time...')
            #    drwsc_time = 'None'
            #    drwsc_objective_val = 'None'
            #    #results_drwsc_dict[param_string]['time'] = 'None'
            #    #results_drwsc_dict[param_string]['drwsc_objective_val'] = 'None'
    
            #else:
            import pdb
            pdb.set_trace()
            if all([phi==1.0, rho==0.5, timelimit==600, mipfocus==1, mipgap==0.1]):
              import pdb
              pdb.set_trace()
              result_drwsc = main_sequential.load_model_and_results(example_string, solution_method, phi=phi, rho=rho, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)
            example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result' +  '.pickle'
            try:
              result_drwsc = main_sequential.load_model_and_results(example_string, solution_method, phi=phi, rho=rho, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)
              print('\nloading model and result for example ', example_file_name, ' for solution method ', solution_method, ' SUCCEEDED!')
              drwsc_objective_val = result.objective_val
              drwsc_time = result_drwsc.time
              print('objective is ', drwsc_objective_val)
              print('time is ', drwsc_time)
              #results_drwsc_dict[param_string]['time'] = drwsc_time
              #results_drwsc_dict[param_string]['drwsc_objective_val'] = drwsc_objective_val
            except:
              print('loading model and result for example ', example_file_name, ' for solution method ', solution_method, ' failed, inserting None')
              drwsc_time = 'None'
              drwsc_objective_val = 'None'
              #results_drwsc_dict[param_string]['time'] = 'None'
              #results_drwsc_dict[param_string]['drwsc_objective_val'] = 'None'
    
    
            ## result file name
            #example_result_file_name = example_string + '_' + solution_method + '_result' + '_phi='+str(phi)+'_rho='+str(rho)+ '.pickle'
            #if not os.path.isfile(example_result_file_name):
            #    print('file ', example_result_file_name, ' does not exist, inserting "None" for objective and time...')
            #    results_drwsc_dict[param_string]['time'] = 'None'
            #    results_drwsc_dict[param_string]['drwsc_objective_val'] = 'None'
    
            ### create lines of results
            TW_tightness = min_wait_time - min_window_duration
            # report the objective values, and solution times.
            if phi==None:
              phi=1.0
            if rho==None:
              rho=0.5        
            results_line = [str(item) for item in [num_customers, max_num_entries, num_scenarios, num_types, prob_compat, TW_tightness, phi, rho, i, milp_lower_bound, milp_upper_bound, maxTimeLimit, drwsc_objective_val, milp_time, drwsc_time]]
            results_lines.append(results_line)

def func(astring):
    if '.' not in astring:
        return astring
    elif len(astring) > 5:
        return astring[:5]
    else:
        return astring

results_lines_cleaned = [['num_customers','max_num_entries','num_scenarios','num_types','prob_compat','TW_tightness','phi','rho','i','milp_lower_bound','milp_upper_bound','maxTimeLimit','drwsc_objective_val','milp_time','drwsc_time']]
results_lines_cleaned = results_lines_cleaned+[[func(astring) for astring in line] for line in results_lines]

if os.path.isfile(out_file_name):
    os.remove(out_file_name)
with open(out_file_name, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerows(results_lines_cleaned)

