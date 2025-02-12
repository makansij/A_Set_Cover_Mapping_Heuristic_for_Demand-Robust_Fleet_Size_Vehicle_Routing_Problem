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
### very small
#num_customers_vals = [3,4]
#num_scenarios_vals = [1]*len(num_customers_vals)

#### very small
#num_customers_vals = [5,6,7,8,9]
#num_scenarios_vals = [1]*len(num_customers_vals)

### small
#num_customers_vals = [5,10, 15]
#num_scenarios_vals = [1]*len(num_customers_vals)

### large
num_customers_vals = [25, 50]
num_scenarios_vals = [1]*len(num_customers_vals)

### large and very_large
#num_customers_vals = [25, 50, 100, 200]
#num_scenarios_vals = [1]*len(num_customers_vals)

## we guess what the maximum number of agents per type will be for solving MILP
max_num_agents = [1]*len(num_scenarios_vals)
assert(len(max_num_agents)==len(num_scenarios_vals))

size_of_problem_tuples = list(zip(num_customers_vals, num_scenarios_vals))

# Compatibility
num_types_vals = [2] #, 4, 8]
prob_compat_vals = [0.1]#, 0.4, 0.8]
#num_types_vals = [2]
#prob_compat_vals = [0.1]

#compatibility_tuples = list(zip(num_types_vals)) #, prob_compat_vals))
compatibility_tuples = num_types_vals #, prob_compat_vals))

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
#solomon_list = ['r101'] # 'c101', 'r201', 'c201']  # 'r201', 'c101', 'c201', 'rc101', 'rc201']
#solomon_list = ['r101', 'r201'] # 'c101', 'r201', 'c201']  # 'r201', 'c101', 'c201', 'rc101', 'rc201']
solomon_list = ['r101']  # 'c101', 'r201', 'c201']  # 'r201', 'c101', 'c201', 'rc101', 'rc201']
# num_customers = number of customers in universe
np.random.seed(0)
# max_wait_time is the maximum amount of time that, after leaving the depot at time 0, and traveling directly to a customer, an agent can wait before servicing that customer.
examples_list = []
for solomon in solomon_list:
    for size_of_problem in size_of_problem_tuples:
        for compat_tuple in compatibility_tuples:
            for time_window_tuple in time_window_tuples:
                num_customers, num_scenarios = size_of_problem
                num_types = compat_tuple
                for i in range(N):
                    # check if example exists
                    params = [str(item) for item in [num_customers, num_scenarios,  num_types, i, solomon]]
                    string_list = ['num_customers', 'num_scenarios',  'num_types', 'i', 'solomon']
                    param_settings = map(lambda atuple: atuple[0]+'='+atuple[1], zip(string_list, params))
                    param_string = '_'.join(param_settings)
                    example_file_name = 'example_' + param_string + '.pickle'
                    examples_list.append(example_file_name)
                    if os.path.isfile(example_file_name):
                        print('pickle file already exists, continuing')
                        continue
    
                    # If not, then create example, and pickle it 
                    print('creating new example ', example_file_name)
                    example = get_example(num_customers, num_types, num_scenarios, solomon=solomon)
                            
                    with open(example_file_name, 'wb') as f:
                        cloudpickle.dump(example, f)
   
with open('examples_list_vrptw_large.txt', 'w') as f:
    for line in examples_list:
        f.write(line[:-7]+'\n')
#with open('examples_list_solomon_new_tiny.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
#with open('examples_list_solomon_new_very_small.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
#with open('examples_list_solomon_new_small.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
#with open('examples_list_solomon_new_large.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
#with open('examples_list_solomon_new_large_and_very_large.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
#
#with open('examples_list_solomon_50_new.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')

#with open('examples_list_solomon_100_trunc.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
#with open('examples_list_solomon_500_trunc.txt', 'w') as f:
#    for line in examples_list:
#        f.write(line+'\n')
