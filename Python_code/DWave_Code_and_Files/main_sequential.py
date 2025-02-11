import cloudpickle
import os
import time
import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import argparse
import networkx as nx
import itertools
import pyomo
import pandas as pd
import pdb
import pyomo.environ as pe
from pyqubo import Array, Placeholder, Constraint

# my files
import utils
import generate_constraints_milp_DRFSMARPTWCC as gen_constr
import generate_objective_milp_DRFSMARPTWCC as gen_obj
import generate_routes as gen_routes
import solve_milp
import build_sets
import solve_demand_robust_weighted_set_cover as solve_drwsc
import solve_arc_based_formulation_dwave
import solve_arc_based_formulation_dwave_cqm
import solve_arc_based_formulation_milp 
import solve_greedy_cqm
import solve_milp_fsvrptw

# vrptw files
import VRPTW

class Result:

    def __init__(self, time, objective_val, data):
        self.time = time
        self.objective_val = objective_val
        self.data = data

class Example:
    
    def __init__(self, time_tables, full_distance_matrix, T, P):
        self.full_distance_matrix = full_distance_matrix
        self.time_tables = time_tables
        self.T = T
        self.P = P
        self.num_scenarios = len(time_tables)
        self.scenarios_dict = get_scenarios(time_tables, full_distance_matrix)
    
class Scenario:
    
    def __init__(self, time_table, distance_matrix):
        self.time_table = time_table
        self.distance_matrix = distance_matrix
        
def get_scenarios(time_tables, full_distance_matrix):
    scenarios_dict = {}
    for sc_ix, time_table in enumerate(time_tables):
        distance_matrix = extract_distance_matrix(time_table, full_distance_matrix)
        scenarios_dict[sc_ix] = Scenario(time_table, distance_matrix)
    return scenarios_dict
        
def extract_distance_matrix(time_table, full_distance_matrix):
    distance_matrix = np.zeros((len(time_table), len(time_table)))
    for i, customer_id_1 in enumerate(time_table.customer_id):
        for j, customer_id_2 in enumerate(time_table.customer_id):
            distance_matrix[i,j] = full_distance_matrix[customer_id_1, customer_id_2]
    return distance_matrix

def get_service_times(num_customers, a, b):
    service_times = np.random.randint(a, b, size=(num_customers))
    service_times= np.concatenate([np.array([0]), service_times], axis=0)
    service_times= np.concatenate([service_times, np.array([0])], axis=0)
    return [0]+service_times+[0]

def get_distance_matrix(num_customers, a, b):
    b = np.random.randint(a, b, size = (num_customers + 2, num_customers + 2))
    full_distance_matrix = (b + b.T)/2
    np.fill_diagonal(full_distance_matrix, 0)
    return full_distance_matrix

def get_time_window(customer_id, distance_matrix, min_wait_time, max_wait_time, min_window_duration):
    d = distance_matrix[0, customer_id]
    wait_time_depot = np.random.randint(min_wait_time, max_wait_time)
    # min_wait_time must be greater than min_window_duration, to ensure that wait_time_depot is greater than min_window_duration
    window_duration = np.random.randint(min_window_duration, wait_time_depot)
    l_i = d + wait_time_depot
    e_i = l_i - window_duration
    return e_i, l_i

def get_type_list(prob_compat, num_types):
    type_list = [0]*num_types
    compat_ix = np.random.randint(0, num_types)
    type_list[compat_ix] = 1.0
    for type_ix in range(num_types):
        if type_ix == compat_ix:
            continue
        else:
            type_list[type_ix] = np.random.choice([0,1], p=[1-prob_compat, prob_compat])
    return type_list

def get_time_table(prob_compat, num_types, service_times, distance_matrix, num_customers, min_wait_time, max_wait_time, min_window_duration, solomon=None):
    # for each customer entry, chose random customer_id, find its distance from depot d_i, choose random e_i < d_i. and choose from uniformly distributed average duration to get l_i.
    # randomly choose one type and insert 1.0.  For all other types, place 1.0 with probability prob_compat.
    # insert service time for randomly chosen customer_id.
    

    if solomon!=None:
        number, capacity, dtimes, demand_array, ready_array, due_array, service_array = parse_problem(solomon, num_customers, tfac = 1)
        # Add entry for original depot
        time_table = pd.DataFrame({'customer_id':[0],
                                 'e_i':[0],                                                                  
                                 'l_i':[np.inf],                                                             
                                 'type':[[1]*num_types],                                                     
                                 's_i':[0]})
    else:
        # Add entry for original depot
        time_table = pd.DataFrame({'customer_id':[0],
                                 'e_i':[0],                                                                  
                                 'l_i':[np.inf],                                                             
                                 'type':[[1]*num_types],                                                     
                                 's_i':[0]})
        
    new_entry = []
    max_num_entries = num_customers
    for ix in range(1, max_num_entries + 1):
        customer_id = np.random.randint(1, num_customers)
        if solomon!=None:
            e_i, l_i = ready_array[customer_id], due_array[customer_id]
            s_i = service_array[customer_id]
        else:
            e_i, l_i = get_time_window(customer_id, distance_matrix, min_wait_time, max_wait_time, min_window_duration)
            s_i = service_times[customer_id]
        type_list = get_type_list(prob_compat, num_types)
        new_entry = [customer_id, e_i, l_i, type_list, s_i]
        time_table.loc[ix] = new_entry
        
    # At the end, add entry for final depot                                         
    time_table.loc[max_num_entries + 1] = [num_customers + 1, 0, np.inf, [1]*num_types, 0]
    return time_table

def get_example(num_customers, num_types, num_scenarios, solomon=None):
    T = num_types 
    if num_types==2:
        prob_compat=0.1
    if num_types==4:
        prob_compat=0.4 
    if num_types==8:
        prob_compat=0.8 

    if solomon!=None:
        number, capacity, dtimes, demand_array, ready_array, due_array, service_array = parse_problem(solomon, num_customers, tfac = 1)

        full_distance_matrix = dtimes                                      
        time_tables = []
        for tt_ix in range(num_scenarios):                                                                   
            # service_times don't matter, and neither do min_wait_time, max_wait_time, min_window_duration
            min_wait_time =0
            max_wait_time=0
            min_window_duration=0
            service_times = []
            time_table = get_time_table(prob_compat, num_types, service_times, full_distance_matrix, num_customers, min_wait_time, max_wait_time, min_window_duration, solomon=solomon)
            time_tables.append(time_table)
    else:
        if min_wait_time <= min_window_duration:                                                             
            print('min_window_duration must be < min_wait_time')
        if min_wait_time >= max_wait_time:                                                                   
            print('min_wait_time must be < max_wait_time, duh.')
        full_distance_matrix = get_distance_matrix(num_customers, a, b)                                      
        time_tables = []
        for tt_ix in range(num_scenarios):                                                                   
            time_table = get_time_table(prob_compat, num_types, service_times, full_distance_matrix, num_customers, min_wait_time, max_wait_time, min_window_duration)
            time_tables.append(time_table)

    # for now, just filling it with None
    P = None
    example = Example(time_tables, full_distance_matrix, T, P)
    return example

def solve_example_drwsc(example, phi=None, rho=None, dwave=False, fleet_size_only=False):
    time_tables = []
    distance_matrices = []
    scenario_agent_types_routes_dict={}
    scenarios_agent_types_purchased = {}

    start_time = time.time()
    # GenerateRoutes 
    for scenario_ix, scenario in example.scenarios_dict.items():
        time_table = scenario.time_table
        distance_matrix = scenario.distance_matrix

        time_tables.append(time_table)
        distance_matrices.append(distance_matrix)
        all_types = range(example.T)
        agent_types_routes_service_times_dict = gen_routes.generate_routes_for_all_agent_types(all_types, time_table, distance_matrix)
        agent_types_routes_dict = gen_routes.extract_routes_only(agent_types_routes_service_times_dict)
        scenario_agent_types_routes_dict[scenario_ix] = agent_types_routes_dict
    end_time = time.time()
    print('finished generating routes, took ', end_time - start_time)

    # BuildSets 
    # generate route sets
    route_set_instances_agent_type_dict = build_sets.get_route_set_instances_for_all_types(time_tables, all_types, scenario_agent_types_routes_dict)  

    # SolveDRWSC
    start_time = time.time()
    S_sets_tuples = solve_drwsc.convert_to_S_sets(route_set_instances_agent_type_dict)
    universe, entry_to_id_dict, id_to_entry_dict, scenario_ix_to_set_dict = build_sets.generate_U(time_tables)
    S_sets = [atuple[0] for atuple in S_sets_tuples]
    print('the size of S_sets is ', len(S_sets))
    print('the size of universe is ', len(universe))

    if dwave:
      model = utils.setup_model_demand_robust_weighted_set_cover_dwave(S_sets, universe, time_tables, entry_to_id_dict)
    else:
      #import pdb
      #pdb.set_trace()
      model = utils.setup_model_demand_robust_weighted_set_cover_2_2(S_sets, universe, time_tables, entry_to_id_dict)
    result = solve_drwsc.solve_demand_robust_weighted_set_cover(model, dwave)
    end_time = time.time()
    print('finished solve_demand_robust_weighted_set_cover, took ', end_time - start_time)

    if dwave:
      print('the result from dwave is ', result)
    else:
      print('objective value is ',  model.objective_fn_expression.expr())

      # To recover the solution
      # first stage purchases:
      for k in range(1 + model.num_scenarios):
          agent_types_purchased = {}
          for s in range(model.num_sets):
              if model.x[k,s].value==1.0:
                  print('k,s',(k,s))
                  agent_type_s = S_sets_tuples[s][1].agent_type
                  if k==0:
                      print(' set s=',s, ' purchased in first stage(k=',k,'), agent type', agent_type_s)
                  else:
                      print(' set s=',s, ' was purchased for scenario k=',k, ' agent type', agent_type_s)
      #                 print('\t set s=', s, ' corresponds to ')
                  if agent_type_s in agent_types_purchased.keys():
                      agent_types_purchased[agent_type_s] += 1
                  else:
                      agent_types_purchased[agent_type_s] = 1    
          scenarios_agent_types_purchased[k] = agent_types_purchased
      model.scenarios_agent_types_purchased = scenarios_agent_types_purchased
    return model, result

def solve_example_vrptw(example, solution_method='cust_insertion'):
    print('solving using solution_method ', solution_method)
    scenario_ix, scenario = list(example.scenarios_dict.items())[0]
    time_table = scenario.time_table
    dist_matrix = scenario.distance_matrix
    
    # convert to time_windows
    time_windows = list(zip(time_table.e_i.values, time_table.l_i.values))
    service_times = list(time_table.s_i.values)

    start_time = time.time()
    if solution_method=='cust_insertion':
        routes = VRPTW.solomon_insertion_heuristic_multiple_routes(dist_matrix, time_windows, service_times) 
        print('routes is ', routes)
        cost = VRPTW.calculate_cost(routes, dist_matrix)
        print('The cost is ', cost)
        data = routes
        objective_val = cost

    elif solution_method=='annealing':
        best_solution, best_cost = VRPTW.simulated_annealing_multi(dist_matrix, time_windows, service_times) 
        print('best solution is ', best_solution)
        print('best cost is ', best_cost)
        objective_val = best_cost
        data = best_solution
    else:
        print(' INVALID SOLUTION METHOD')

    elapsed_time = time.time() - start_time

    result = Result(elapsed_time, objective_val, data)

    return None, result

def solve_example_fs_only(example, dwave=False, solution_method='cust_insertion', sampler=False, penalty=4.0, model_type='BQM', find_feasible=False, multiple_paths=False, threshold=None, mpi_flag=False, filter_flag=False, ignore_setup_time=False, annealing_pause=False):
    print('penalty is ', penalty) 
    time_tables = []
    distance_matrices = []
    scenario_agent_types_routes_dict={}
    scenarios_agent_types_purchased = {}

    scenario_ix, scenario = list(example.scenarios_dict.items())[0]
    time_table = scenario.time_table
    distance_matrix = scenario.distance_matrix

    if solution_method=='milp':
        start_time = time.time()
        m, result = solve_milp_fsvrptw.solve_fsvrptw(time_table, distance_matrix)
        end_time = time.time()
        elapsed_time = end_time - start_time
        print('finished solving using milp, took ', elapsed_time)
        objective_val = m.objective_fn_expression.expr()
        # get result
        print('objective value is ', objective_val)
        data = None
        result = Result(elapsed_time, objective_val, data)
        model = m

    if solution_method=='arc_based_milp':
        m, result = solve_arc_based_formulation_milp.solve_arc_based(time_table, distance_matrix, ignore_setup_time=ignore_setup_time)
        print('finished solving using milp, took ', result[0])
        objective_val = m.objective_fn_expression.expr()
        # get result
        print('objective value is ', objective_val)
        data = result[2]
        elapsed_time = result[0]
        result = Result(elapsed_time, objective_val, data)
        model = m

    if solution_method=='cust_insertion':
        start_time = time.time()
        agent_type = 0
        all_types = True
        routed_customers = []
        num_entries = len(time_table)
        compatibility_heuristic=False
        phi=None
        rho=None
        # GenerateRoutes 
        all_routes_service_times_tuples, routed_compatible_customers = gen_routes.generate_all_routes_agent_type(agent_type, time_table, distance_matrix, routed_customers, num_entries, compatibility_heuristic, phi, rho, all_types=all_types)
        end_time = time.time()
        elapsed_time = end_time - start_time
        print('finished generating routes, took ', elapsed_time)

        # get result
        objective_val = len(all_routes_service_times_tuples)
        print('objective value is ', objective_val)

        result = Result(elapsed_time, objective_val, all_routes_service_times_tuples)
        model = None

    if solution_method=='arc_based':
        if model_type=='BQM':
            model, result = solve_arc_based_formulation_dwave.solve_arc_based(time_table, distance_matrix, dwave=dwave, sampler=sampler, penalty=penalty)
            #model, result = solve_arc_based_formulation_dwave_cqm.solve_arc_based(time_table, distance_matrix, dwave=dwave)
            elapsed_time, objective_val, broken_constr_dict, num_violated, time_to_solution = result
            data= (broken_constr_dict, num_violated, time_to_solution)
            result = Result(elapsed_time, objective_val, data)
        if model_type=='CQM':
            model, result = solve_arc_based_formulation_dwave_cqm.solve_arc_based(time_table, distance_matrix, dwave=dwave, sampler=sampler, find_feasible=find_feasible, penalty=penalty, annealing_pause=annealing_pause)
            elapsed_time, objective_val, broken_constr_dict, num_violated, time_to_solution = result 
            data= (broken_constr_dict, num_violated, time_to_solution)
            result = Result(elapsed_time, objective_val, data)

    if solution_method=='greedy':
        if model_type=='CQM':
            cqm_model, final_path_objects, elapsed_time = solve_greedy_cqm.solve_greedy(time_table, distance_matrix, dwave=dwave, sampler=sampler, multiple_paths=multiple_paths, threshold=threshold, filter_flag=filter_flag, penalty=penalty, ignore_setup_time=ignore_setup_time)

            model = cqm_model
            objective_val = len(final_path_objects)
            data = (final_path_objects)
            result = Result(elapsed_time, objective_val, data)
 
    return model, result

def solve_example_MILP(example, P, timelimit=None, mipfocus=None, mipgap=None):
    P = int(P)
    print('solving using milp')
    time_tables = []
    distance_matrices = []
    
    # GenerateRoutes
    for scenario_ix, scenario in example.scenarios_dict.items():                                                      
        time_table = scenario.time_table                                                                              
        distance_matrix = scenario.distance_matrix 
        time_tables.append(time_table)                                                                                
        distance_matrices.append(distance_matrix)
        
    T = example.T
    
    start_time = time.time()
    model = utils.setup_model_milp_DRFSMARPTWCC(time_tables, distance_matrices, T, P)
    end_time = time.time()
    print('finished setup_model_milp_DRFSMARPTWCC, took ', end_time - start_time)

    start_time = time.time()
    model = gen_constr.generate_constraints(model)
    end_time = time.time()
    print('finished generating constraints, took ', end_time - start_time)
    model = gen_obj.generate_objective(model)
    print('finished generating constraints')
    solver = pyomo.opt.SolverFactory('gurobi')

    # add solver options here
    if timelimit:
        solver.options['timelimit'] = timelimit
    if mipfocus:
        solver.options['MIPFocus'] = mipfocus
    if mipgap:
        solver.options['MIPGap'] = mipgap

    print('solving MIP with settings: \n\t timelimit=',timelimit, '\n\t mipfocus=',mipfocus, '\n\t mipgap=',mipgap) 

    result = solver.solve(model)
    print(result)
    # Interpret solution

    # set the values for t:
    for t in range(model.T.value):
        for p in range(model.P.value):
            if model.y[t,p].value==1:
                print('t=',t,'p=',p,' was purchased in first stage')

    # Interpret solution

    for s in range(model.num_stages):
        for k in range(model.num_scenarios):
            time_table_k = model.scenarios[k]['time_table']
            num_nodes = len(time_table_k) - 2
            for t in range(model.T.value):
                for p in range(model.P.value):
                    for i in range(num_nodes + 2):
                        for j in range(num_nodes + 2):
                            if model.x[s,k,t,p,i,j].value==1.0:
                                print('in stage s=', s, ' and scenario k=', k, ' agent p=', p , ' of type t=', t, ' goes from i=', i, ' to customer j=', j)
    return model, result

def load_example(example_string):
    with open(example_string+'.pickle', 'rb') as f:
        loaded_example = cloudpickle.load(f)
    return loaded_example

def get_max_P(example_string, drwsc_params_list):
    solution_method = 'drwsc'
    P_values = []
    for drwsc_params in itertools.product(*drwsc_params_list):
      phi, rho = drwsc_params
      P_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_P'+  '.pickle'
      if os.path.isfile(P_file_name):
        try:
          with open(P_file_name, 'rb') as f:
              loaded_P = cloudpickle.load(f)
          P_values.append(loaded_P)
        except:
          print('loading P value for ', P_file_name, ' failed')
      P_max_val = max(P_values)
      return P_max_val
      

def load_model_and_results(example_string, solution_method, phi=None, rho=None, timelimit=None, mipfocus=None, mipgap=None):
    if solution_method=='milp':
      example_file_name = example_string  +'_timelimit='+str(int(timelimit)) +  '_mipfocus='+str(int(mipfocus))+ '_mipgap='+str(mipgap) +  '_' + solution_method + '_result' +  '.pickle'
      with open(example_file_name, 'rb') as f:
          loaded_result = cloudpickle.load(f)

    elif solution_method=='drwsc':
      example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result' +  '.pickle'
      with open(example_file_name, 'rb') as f:
          loaded_result = cloudpickle.load(f)

    elif solution_method=='drwsc_dwave':
      example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result' +  '.pickle'
      with open(example_file_name, 'rb') as f:
          loaded_result = cloudpickle.load(f)
    else:
      print('solution method must be either milp, drwsc, or drwsc_dwave')

    return  loaded_result

def load_model_and_results_fs_only(example_string, solution_method, sampler=None, penalty=4.0, model_type='BQM', find_feasible=False, multiple_paths=False, threshold=None, mpi_flag=False, filter_flag=False, annealing_pause=False):
    if solution_method=='arc_based_milp':
        result_file_name = example_string  + '_fs_only_solution_method=' + solution_method + '_sampler='+ sampler + '_model_type='+str(model_type)+ '_find_feasible='+str(find_feasible) + '_multiple_paths='+str(multiple_paths) + '_threshold='+str(threshold)+ '_mpi_flag='+str(mpi_flag) + '_result' +  '.pickle'
    else:
        result_file_name = example_string  + '_fs_only_solution_method=' + solution_method + '_sampler='+ sampler + '_model_type='+str(model_type)+ '_find_feasible='+str(find_feasible) + '_multiple_paths='+str(multiple_paths) + '_threshold='+str(threshold)+ '_mpi_flag='+str(mpi_flag)+ '_annealing_pause='+str(annealing_pause) + '_result' +  '.pickle'
    print('result_file_name is ',result_file_name)

    with open(result_file_name, 'rb') as f:
        loaded_result = cloudpickle.load(f)

    return  loaded_result

def load_model_and_results_vrptw(example_string, solution_method):
    result_file_name = example_string  +'_vrptw'+'_solution_method=' + solution_method + '_result' +  '.pickle'
    print('result_file_name is ',result_file_name)
    with open(result_file_name, 'rb') as f:
        loaded_result = cloudpickle.load(f)

    return  loaded_result

def save_model_and_results(example_string, solution_method, model, result, phi=None, rho=None, timelimit=None, mipfocus=None, mipgap=None, P=None):
    # default values are phi=1.0, rho = 0.5
    if solution_method=='milp':

      example_file_name = example_string  + '_timelimit='+str(int(timelimit))+  '_mipfocus='+str(int(mipfocus))+ '_mipgap='+str(mipgap) + '_' + solution_method + '_result' +  '.pickle'
      if os.path.isfile(example_file_name):
        try:
          os.remove(example_file_name)
        except:
          pass
      with open(example_string + '_timelimit='+str(int(timelimit)) +  '_mipfocus='+str(int(mipfocus))+ '_mipgap='+str(mipgap)  + '_' + solution_method + '_result'+  '.pickle', 'wb') as f:
          cloudpickle.dump(result, f)

    elif solution_method=='drwsc':
      # write results
      example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result'+  '.pickle'
      if os.path.isfile(example_file_name):
        try:
          os.remove(example_file_name)
        except:
          pass
      with open(example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result'+  '.pickle', 'wb') as f:
          cloudpickle.dump(result, f)

      # write P
      example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_P'+  '.pickle'
      if os.path.isfile(example_file_name):
        try:
          os.remove(example_file_name)
        except:
          pass
      with open(example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_P'+  '.pickle', 'wb') as f:
          cloudpickle.dump(P, f)

    elif solution_method=='drwsc_dwave':
      # write results
      example_file_name = example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result'+  '.pickle'
      if os.path.isfile(example_file_name):
        try:
          os.remove(example_file_name)
        except:
          pass
      with open(example_string  + '_phi='+str(phi)+'_rho='+str(rho)+ '_' + solution_method + '_result'+  '.pickle', 'wb') as f:
          cloudpickle.dump(result, f)

def save_model_and_results_fs_only(example_string, solution_method, model, result, sampler='LeapHybridSampler', penalty=4.0, model_type='BQM', find_feasible=False, multiple_paths=False, threshold=None, mpi_flag=False, filter_flag=False, annealing_pause=False):
    if solution_method=='arc_based_milp':
        result_file_name = example_string  + '_fs_only_solution_method=' + solution_method + '_sampler='+ sampler + '_model_type='+str(model_type)+ '_find_feasible='+str(find_feasible) + '_multiple_paths='+str(multiple_paths) + '_threshold='+str(threshold)+ '_mpi_flag='+str(mpi_flag) + '_result' +  '.pickle'
    else:
        result_file_name = example_string  + '_fs_only_solution_method=' + solution_method + '_sampler='+ sampler + '_model_type='+str(model_type)+ '_find_feasible='+str(find_feasible) + '_multiple_paths='+str(multiple_paths) + '_threshold='+str(threshold)+ '_mpi_flag='+str(mpi_flag)+ '_annealing_pause='+str(annealing_pause) + '_result' +  '.pickle'
    if os.path.isfile(result_file_name):
      try:
        os.remove(result_file_name)
      except:
        pass
    with open(result_file_name, 'wb') as f:
        cloudpickle.dump(result, f)
    print('result saved as ', result_file_name)

def save_model_and_results_vrptw(example_string, solution_method, model, result):
    result_file_name = example_string  + '_vrptw_solution_method=' + solution_method + '_result' + '.pickle'
    if os.path.isfile(result_file_name):
      try:
        os.remove(result_file_name)
      except:
        pass
    with open(result_file_name, 'wb') as f:
        cloudpickle.dump(result, f)
    print('result saved as ', result_file_name)

def get_max_num_agents_over_all_types(model):
    # for each agent type, get max over all scenarios
    agent_type_max={}
    for agent_type in range(model.num_types):
        agent_type_max[agent_type] = 0
        curr_max = 0
        # skip first stage - we will add it after taking the max
        for k in range(1, model.num_scenarios):
            if model.scenarios_agent_types_purchased[k]=={}:
                continue
            if agent_type not in model.scenarios_agent_types_purchased[k].keys():
                continue
            num_agents_purchased_scenario_k = model.scenarios_agent_types_purchased[k][agent_type]
            if  num_agents_purchased_scenario_k > curr_max:
                agent_type_max[agent_type] = num_agents_purchased_scenario_k

        # add first stage purchases, if agent_type was purchased in first stage
        if agent_type in model.scenarios_agent_types_purchased[0].keys():
            agent_type_max[agent_type] = agent_type_max[agent_type] + model.scenarios_agent_types_purchased[0][agent_type]

    P = max(agent_type_max.values())
    return P

def parse_problem(name, num_customers, tfac = 1):                                                                       
    num_examples = (num_customers//100) + 1
    lines=[]
    for example_ix in range(num_examples):
        #import pdb
        #pdb.set_trace()
        filename='./VRPTW/problems/' + name[:-1] + str(example_ix+1)+ '.txt'
        with open(filename) as csvfile:                                                                          
            lines_ix = csvfile.readlines()                                                                          
        lines.append(lines_ix)
    #import pdb
    #pdb.set_trace()
    lines = list(itertools.chain.from_iterable(lines))
    demand = []                           
    coord = []                           
    ready = []                          
    due = []                           
    service = []                      
    for ix,line in enumerate(lines):                                                                               
        row = line.split()                                                                           
        if len(row) == 2 and row[0][0].isdigit():                                                    
            number = int(row[0])                                                                     
            capacity = int(row[1])                                                                   
        if len(row) < 5 or not row[0][0].isdigit():                                                  
            continue                                                                                 
        coord.append(np.array([tfac*float(row[1]), tfac*float(row[2])]))                             
        demand.append(float(row[3]))                                                                 
        ready.append(tfac*float(row[4]))                                                             
        due.append(tfac*float(row[5]))                                                               
        service.append(tfac*float(row[6]))                                                           
    n = len(demand)                                                                                      
    dtimes = np.zeros((n,n))
    for i in range(n):                                                                                   
        for j in range(n):                                                                               
            dtimes[i,j] = np.linalg.norm(coord[i] - coord[j])                                            
    return number, capacity, dtimes, np.array(demand), np.array(ready), np.array(due), np.array(service)


if __name__ == "__main__":
    # stuff only to run when not called via 'import' here
    ##'python3 main_sequential.py  --example example_1_20_15_15_5_8_8_0.8_50_40_5 --phi=0.5 --rho=0.5'
    parser = argparse.ArgumentParser(description='solve example given')
    parser.add_argument('--example', type=str, default='', help='which example? ')
    parser.add_argument('--phi', type=str, default=None, help='what value for phi?')
    parser.add_argument('--rho', type=str, default=None, help='what value for rho?')
    parser.add_argument('--timelimit', type=str, default=None, help='what value for the timelimit')
    parser.add_argument('--mipfocus', type=str, default=None, help='what value for the mipfocus')
    parser.add_argument('--mipgap', type=str, default=None, help='what value for the mipgap')
    parser.add_argument('--solution_method', type=str, default=None, help='which solution method')
    parser.add_argument('--fs_only', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--dwave', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--P', type=str, default=None, help='what value for P')
    parser.add_argument('--sampler', type=str, default='LeapHybridSampler', help='what type of sampler?')
    parser.add_argument('--penalty', type=float, default=None, help='what penalty to use? (only relevant for BQM model)')
    parser.add_argument('--find_feasible', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--model_type', type=str, default='BQM', help='what type of model?')
    parser.add_argument('--multiple_paths', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--threshold', type=float, default=None, help='what value for the threshold to use?')
    parser.add_argument('--mpi_flag', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--annealing_pause', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--filter_flag', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--ignore_setup_time', action=argparse.BooleanOptionalAction, default=False)

    ## to run for vrptw:
    ##'python3 main_sequential.py  --example <example name> --solution_method cust_insertion --vrptw'
    ##'python3 main_sequential.py  --example <example name> --solution_method annealing --vrptw'

    parser.add_argument('--vrptw', action=argparse.BooleanOptionalAction, default=False)

    args = parser.parse_args()
    example_string = args.example
    phi = args.phi
    rho = args.rho
    timelimit = args.timelimit
    mipfocus = args.mipfocus
    mipgap = args.mipgap
    dwave = args.dwave
    solution_method = args.solution_method
    P = args.P
    fs_only = args.fs_only
    sampler = args.sampler
    penalty = args.penalty
    model_type = args.model_type
    find_feasible = args.find_feasible
    multiple_paths = args.multiple_paths
    threshold = args.threshold
    mpi_flag = args.mpi_flag
    filter_flag = args.filter_flag
    ignore_setup_time = args.ignore_setup_time
    annealing_pause = args.annealing_pause
    vrptw = args.vrptw

    if fs_only:
        if solution_method not in ['cust_insertion','arc_based_milp','arc_based', 'milp', 'greedy']:
            raise ValueError('solution method must be either cust_insertion,arc_based, greedy or milp')
    elif vrptw:
        if solution_method not in ['cust_insertion', 'annealing']:
            raise ValueError('solution method must be either cust_insertion or annealing')

    else:
        if solution_method not in ['milp', 'drwsc', 'drwsc_dwave']:
            raise ValueError('solution method must be either milp, drwsc, or drwsc_dwave')

    #load example
    print('loading example ', example_string)

    if '.pickle' ==example_string[-7:]:
        example_string=example_string[:-7]
    example = load_example(example_string)
   
    if vrptw:
        print('solving vrptw')
        model, result = solve_example_vrptw(example, solution_method)

        # save model and result
        save_model_and_results_vrptw(example_string, solution_method, model, result)

        
    if fs_only:
        print('solving fs_only')
        model, result = solve_example_fs_only(example, dwave=dwave, solution_method=solution_method, sampler=sampler, penalty=penalty, model_type=model_type, find_feasible=find_feasible, multiple_paths=multiple_paths, threshold=threshold, mpi_flag=mpi_flag, filter_flag=filter_flag, ignore_setup_time=ignore_setup_time, annealing_pause=annealing_pause)
        # save model and result
        save_model_and_results_fs_only(example_string, solution_method, model, result, sampler=sampler, penalty=penalty, model_type=model_type, find_feasible=find_feasible, multiple_paths=multiple_paths, threshold=threshold, mpi_flag=mpi_flag, filter_flag=filter_flag, annealing_pause=annealing_pause)

    # solving drwsc   
    else: 
        if solution_method=='drwsc':
    
            # === Solve using drwsc and save P
            dwave = False
            print('solving example  ', example_string, ' using drwsc ')
            start_time = time.time()
            model, result = solve_example_drwsc(example, phi, rho, dwave)
            end_time = time.time()
            print('total time was ', end_time - start_time)
            if len(result)==2:
                result = result[0] 
            result.time = end_time - start_time
            result.objective_val = model.objective_fn_expression.expr()
            # pickle the model and results
            P = get_max_num_agents_over_all_types(model)
            save_model_and_results(example_string, 'drwsc', model, result, phi=phi, rho=rho, P=P)
    
        elif solution_method=='drwsc_dwave':
    
            # === Solve using drwsc plus Dwave
            dwave = True
            print('solving example  ', example_string, ' using drwsc ')
            start_time = time.time()
            model, result_dict = solve_example_drwsc(example, phi, rho, dwave)
            end_time = time.time()
            print('total time was ', end_time - start_time)
            total_time = end_time - start_time
            if len(result_dict)==2:
                result = Result(total_time, result_dict[0]['z'], result_dict[0]) 
            else:
                result = Result(total_time, result_dict['z'], result_dict) 
            # pickle the model and results
            save_model_and_results(example_string, 'drwsc_dwave', model, result, phi=phi, rho=rho)
    
        elif solution_method=='milp':
    
            # === Solve using MILP
            start_time = time.time()
            try:
              model, result = solve_example_MILP(example, P, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)
              end_time = time.time()
              print('total time was ', end_time - start_time)
            except:
              print('\nsolving MILP was completely aborted')
              model = None
              result = None
              
            # pickle the model and results
            save_model_and_results(example_string, 'milp', model, result, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap)

#dummy
