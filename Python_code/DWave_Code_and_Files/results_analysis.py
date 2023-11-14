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
import main

## Size of Problem
num_customers_vals = [5, 10, 15] 
max_num_entries_vals = [5, 10, 15] 
num_scenarios_vals = [1, 3, 5]
# we guess what the maximum number of agents will be for solving MILP
max_num_agents = [5, 6, 8]

#num_customers_vals = [5,7]
#max_num_entries_vals = [5,7]
#num_scenarios_vals = [2,3]
## we guess what the maximum number of agents per type will be for solving MILP
#max_num_agents = [5,8]

size_of_problem_tuples = list(zip(num_customers_vals, max_num_entries_vals, num_scenarios_vals, max_num_agents))

# Compatibility
num_types_vals = [2, 4, 8]
prob_compat_vals = [0.1, 0.4, 0.8]

compatibility_tuples = list(zip(num_types_vals, prob_compat_vals))

### Tightness of Time Windows =  (min_wait_time - min_window_duration)
max_wait_time_vals = [10, 15, 50] 
min_wait_time_vals = [2, 10, 40] 
min_window_duration_vals = [1, 3, 5]

## Tightness of Time Windows =  (min_wait_time - min_window_duration)
#max_wait_time_vals = [15, 50] 
#min_wait_time_vals = [10, 40] 
#min_window_duration_vals = [3, 5]

# zip them
time_window_tuples = list(zip(max_wait_time_vals, min_wait_time_vals, min_window_duration_vals))

a = 1 
b = 20
# num_customers = number of customers in universe
np.random.seed(0)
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

    # removing the new line characters
    with open(examples_list_file_name) as f:
        lines = [line.rstrip() for line in f] 

    for example_string in lines: 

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
        example_model_file_name = example_string +  '_' + solution_method + '_model.pickle'

        if not os.path.isfile(example_model_file_name):
            print('file ', example_model_file_name, ' does not exist, inserting "None" for objective and time....')
            milp_time = 'None'
            milp_objective_val = 'None'
            #results_milp_dict[param_string]['time'] = milp_time
            #results_milp_dict[param_string]['milp_objective_val'] = milp_objective_val

        else:
          try: 
            model_milp, result_milp = main.load_model_and_results(example_string, solution_method, phi=None, rho=None)
            print('loading model and result for example ', example_string, ' for solution method ', solution_method, ' SUCCEEDED!')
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
            print('loading model and result for example ', example_string, ' for solution method ', solution_method, ' failed, inserting None')
            milp_time = 'None'
            maxTimeLimit='None'
            milp_lower_bound = 'None'
            milp_upper_bound = 'None'

        ## result file name
        #example_result_file_name = example_string + '_' + solution_method + '_result.pickle'
        #if not os.path.isfile(example_result_file_name):
        #    print('file ', example_result_file_name, ' does not exist, inserting "None" for objective and time....')
        #    results_milp_dict[param_string]['time'] = 'None'
        #    results_milp_dict[param_string]['milp_objective_val'] = 'None'

        ### check DRWSC 
        solution_method = 'drwsc' 
        phi = None
        rho = None
        # model file name
        example_model_file_name = example_string + '_' + solution_method + '_model' + '_phi='+str(phi)+'_rho='+str(rho)+ '.pickle'

        if not os.path.isfile(example_model_file_name):
            print('file ', example_model_file_name, ' does not exist, inserting "None" for objective and time...')
            drwsc_time = 'None'
            drwsc_objective_val = 'None'
            #results_drwsc_dict[param_string]['time'] = 'None'
            #results_drwsc_dict[param_string]['drwsc_objective_val'] = 'None'

        else:
          try:
            model_drwsc, result_drwsc = main.load_model_and_results(example_string, solution_method, phi=None, rho=None)
            print('\nloading model and result for example ', example_string, ' for solution method ', solution_method, ' SUCCEEDED!')
            drwsc_objective_val = model_drwsc.objective_fn_expression.expr()
            drwsc_time = model_drwsc.time
            print('objective is ', drwsc_objective_val)
            print('time is ', drwsc_time)
            #results_drwsc_dict[param_string]['time'] = drwsc_time
            #results_drwsc_dict[param_string]['drwsc_objective_val'] = drwsc_objective_val
          except:
            print('loading model and result for example ', example_string, ' for solution method ', solution_method, ' failed, inserting None')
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

