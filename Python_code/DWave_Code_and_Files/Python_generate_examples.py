#!/usr/bin/env python
# coding: utf-8


# libraries
import networkx as nx
import random
import numpy as np
import itertools
import pyomo.environ as pe
import pyomo
import pandas as pd
import os.path
import cloudpickle

# my files
import utils
import generate_constraints_milp_DRFSMARPTWCC as gen_constr
import generate_objective_milp_DRFSMARPTWCC as gen_obj
import generate_routes as gen_routes
import solve_milp
import build_sets
import solve_demand_robust_weighted_set_cover as solve_drwsc
from main_sequential import *

# Size of Problem
num_customers_vals = [500]
max_num_entries_vals = [500]
num_scenarios_vals = [10]

#num_customers_vals = [200]
#max_num_entries_vals = [200]
#num_scenarios_vals = [5]

#num_customers_vals = [99]
#max_num_entries_vals = [99]
#num_scenarios_vals = [5]

#num_customers_vals = [35, 50]
#max_num_entries_vals = [35, 50]
#num_scenarios_vals = [3, 5]

#num_customers_vals = [5, 10, 15, 25]
#max_num_entries_vals = [5, 10, 15, 25]
#num_scenarios_vals = [2, 3, 5, 3]

#num_customers_vals = [5]
#max_num_entries_vals = [5]
#num_scenarios_vals = [1]

#num_customers_vals = [5,7]
#max_num_entries_vals = [5,7]
#num_scenarios_vals = [2,3]
## we guess what the maximum number of agents per type will be for solving MILP
max_num_agents = [1]*len(num_scenarios_vals)
assert(len(max_num_agents)==len(num_scenarios_vals))

size_of_problem_tuples = list(zip(num_customers_vals, max_num_entries_vals, num_scenarios_vals, max_num_agents))

# Compatibility
num_types_vals = [2, 4, 8]
prob_compat_vals = [0.1, 0.4, 0.8]
#num_types_vals = [2]
#prob_compat_vals = [0.1]

compatibility_tuples = list(zip(num_types_vals, prob_compat_vals))

# Tightness of Time Windows =  (min_wait_time - min_window_duration)
#max_wait_time_vals = [10, 15, 50] 
#min_wait_time_vals = [2, 10, 40] 
#min_window_duration_vals = [1, 3, 5]
max_wait_time_vals = [10]
min_wait_time_vals = [2]
min_window_duration_vals = [1]

# zip them
time_window_tuples = list(zip(max_wait_time_vals, min_wait_time_vals, min_window_duration_vals))

a = 1 
b = 20
N = 5
solomon_list = ['r101'] # 'r201', 'c101', 'c201', 'rc101', 'rc201']
# num_customers = number of customers in universe
np.random.seed(0)
# max_wait_time is the maximum amount of time that, after leaving the depot at time 0, and traveling directly to a customer, an agent can wait before servicing that customer.
examples_list = []
for solomon in solomon_list:
    for size_of_problem in size_of_problem_tuples:
        for compat_tuple in compatibility_tuples:
            for time_window_tuple in time_window_tuples:
                num_customers, max_num_entries, num_scenarios, num_agents = size_of_problem
                num_types, prob_compat = compat_tuple
                max_wait_time, min_wait_time, min_window_duration = time_window_tuple
                for i in range(N):
                    # check if example exists
                    params = [str(item) for item in [a, b, num_customers, max_num_entries, num_scenarios, num_agents, num_types, prob_compat, max_wait_time, min_wait_time, min_window_duration, i, solomon]]
                    string_list = ['a', 'b', 'num_customers', 'max_num_entries', 'num_scenarios', 'num_agents', 'num_types', 'prob_compat', 'max_wait_time', 'min_wait_time', 'min_window_duration', 'i', 'solomon']
                    param_settings = map(lambda atuple: atuple[0]+'='+atuple[1], zip(string_list, params))
                    param_string = '_'.join(param_settings)
                    example_file_name = 'example_' + param_string + '.pickle'
                    examples_list.append(example_file_name)
                    if os.path.isfile(example_file_name):
                        print('pickle file already exists, continuing')
                        continue
    
                    # If not, then create example, and pickle it 
                    print('creating new example ', example_file_name)
                    example = get_example(a, b, num_customers, min_wait_time, max_wait_time, max_num_entries, prob_compat, num_types, num_scenarios, min_window_duration, num_agents, solomon=solomon)
        
                    with open(example_file_name, 'wb') as f:
                        cloudpickle.dump(example, f)
    
#with open('examples_list_random.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')

#with open('examples_list_solomon_100_trunc.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
with open('examples_list_solomon_500_trunc.txt', 'w') as f:
    for line in examples_list:
        f.write(line+'\n')
