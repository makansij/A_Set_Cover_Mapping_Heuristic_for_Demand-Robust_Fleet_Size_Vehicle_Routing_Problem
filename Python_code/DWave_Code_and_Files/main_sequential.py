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

# my files
import utils
import generate_constraints_milp_DRFSMARPTWCC as gen_constr
import generate_objective_milp_DRFSMARPTWCC as gen_obj
import generate_routes as gen_routes
import solve_milp
import build_sets
import solve_demand_robust_weighted_set_cover as solve_drwsc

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

def get_time_table(max_num_entries, prob_compat, num_types, service_times, distance_matrix, num_customers, min_wait_time, max_wait_time, min_window_duration, solomon=None):
    # for each customer entry, chose random customer_id, find its distance from depot d_i, choose random e_i < d_i. and choose from uniformly distributed average duration to get l_i.
    # randomly choose one type and insert 1.0.  For all other types, place 1.0 with probability prob_compat.
    # insert service time for randomly chosen customer_id.
    

    if solomon!=None:
        number, capacity, dtimes, demand_array, ready_array, due_array, service_array = parse_problem(solomon, tfac = 1)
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

def get_example(a, b, num_customers, min_wait_time, max_wait_time, max_num_entries, prob_compat, num_types, num_scenarios, min_window_duration, num_agents, solomon=None):
    T = num_types 
    P = num_agents

    service_times = get_service_times(num_customers, a, b)                                               
    if solomon!=None:
        number, capacity, dtimes, demand_array, ready_array, due_array, service_array = parse_problem(solomon, tfac = 1)

        full_distance_matrix = dtimes                                      
        time_tables = []
        for tt_ix in range(num_scenarios):                                                                   
            time_table = get_time_table(max_num_entries, prob_compat, num_types, service_times, full_distance_matrix, num_customers, min_wait_time, max_wait_time, min_window_duration, solomon=solomon)
            time_tables.append(time_table)
    else:
        if min_wait_time <= min_window_duration:                                                             
            print('min_window_duration must be < min_wait_time')
        if min_wait_time >= max_wait_time:                                                                   
            print('min_wait_time must be  < max_wait_time, duh.')
        full_distance_matrix = get_distance_matrix(num_customers, a, b)                                      
        time_tables = []
        for tt_ix in range(num_scenarios):                                                                   
            time_table = get_time_table(max_num_entries, prob_compat, num_types, service_times, full_distance_matrix, num_customers, min_wait_time, max_wait_time, min_window_duration)
            time_tables.append(time_table)

    example = Example(time_tables, full_distance_matrix, T, P)
    return example

def solve_example_drwsc(example, phi=None, rho=None, dwave=False):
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
        import pdb
        pdb.set_trace()
        filename='./problems/' + name[:-1] + str(example_ix+1)+ '.txt'
        with open(filename) as csvfile:                                                                          
            lines_ix = csvfile.readlines()                                                                          
        lines.append(lines_ix)
    import pdb
    pdb.set_trace()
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

#def parse_problem(name, num_customers, tfac = 1):                                                                       
#    num_examples = (num_customers//100) + 1
#    list_of_dtimes=[]
#    list_of_ready_arrays=[]
#    list_of_due_arrays=[]
#    list_of_service_arrays=[]
#
#    for example_ix in range(num_examples):
#        filename='./problems/' + name[:-1] + str(example_ix+1)+ '.txt'
#        with open(filename) as csvfile:                                                                          
#            lines = csvfile.readlines()                                                                          
#            demand = []                                                                                          
#            coord = []                                                                                           
#            ready = []                                                                                           
#            due = []                                                                                             
#            service = []                                                                                         
#            for line in lines:                                                                                   
#                row = line.split()                                                                               
#                if len(row) == 2 and row[0][0].isdigit():                                                        
#                    number = int(row[0])                                                                         
#                    capacity = int(row[1])                                                                       
#                if len(row) < 5 or not row[0][0].isdigit():                                                      
#                    continue                                                                                     
#                coord.append(np.array([tfac*float(row[1]), tfac*float(row[2])]))                                 
#                demand.append(float(row[3]))                                                                     
#                ready.append(tfac*float(row[4]))                                                                 
#                due.append(tfac*float(row[5]))                                                                   
#                service.append(tfac*float(row[6]))                                                               
#        n = len(demand)                                                                                          
#        dtimes = np.zeros((n,n))                                                                                 
#        for i in range(n):                                                                                       
#            for j in range(n):                                                                                   
#                dtimes[i,j] = np.linalg.norm(coord[i] - coord[j])
#        number, capacity, dtimes, demand_array, ready_array, due_array, service_array = number, capacity, dtimes, np.array(demand), np.array(ready), np.array(due), np.array(service)
#        list_of_dtimes.append(dtimes)
#        list_of_ready_arrays.append(ready_array)
#        list_of_due_arrays.append(due_array)
#        list_of_service_arrays.append(service_array)
#
#    dtimes_array_concat = np.concatenate(list_of_dtimes,axis=0)
#    ready_array_concat = np.concatenate(list_of_ready_arrays,axis=0)
#    due_array_concat = np.concatenate(list_of_due_arrays,axis=0)
#    service_array_concat = np.concatenate(list_of_service_arrays,axis=0)
#
#    return number, capacity, dtimes_array_concat, demand_array, ready_array_concat, due_array_concat, service_array_concat

  
#def parse_problem(name, tfac = 1):                                                                   
#    filename='./problems/'+name+'.txt'
#    with open(filename) as csvfile:                                                                      
#        lines = csvfile.readlines()                                                                      
#        demand = []                                                                                      
#        coord = []                                                                                       
#        ready = []                                                                                       
#        due = []                                                                                         
#        service = []                                                                                     
#        for ix,line in enumerate(lines):                                                                               
#            row = line.split()                                                                           
#            if len(row) == 2 and row[0][0].isdigit():                                                    
#                number = int(row[0])                                                                     
#                capacity = int(row[1])                                                                   
#            if len(row) < 5 or not row[0][0].isdigit():                                                  
#                continue                                                                                 
#            # uncomment these two lines if you want to remove the depot:
#            #if float(row[3])==0.0:
#            #    continue
#            coord.append(np.array([tfac*float(row[1]), tfac*float(row[2])]))                             
#            demand.append(float(row[3]))                                                                 
#            ready.append(tfac*float(row[4]))                                                             
#            due.append(tfac*float(row[5]))                                                               
#            service.append(tfac*float(row[6]))                                                           
#    n = len(demand)                                                                                      
#    dtimes = np.zeros((n,n))                                                                             
#    for i in range(n):                                                                                   
#        for j in range(n):                                                                               
#            dtimes[i,j] = np.linalg.norm(coord[i] - coord[j])                                            
#    return number, capacity, dtimes, np.array(demand), np.array(ready), np.array(due), np.array(service)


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
    parser.add_argument('--P', type=str, default=None, help='what value for P')
    args = parser.parse_args()
    example_string = args.example
    phi = args.phi
    rho = args.rho
    timelimit = args.timelimit
    mipfocus = args.mipfocus
    mipgap = args.mipgap
    solution_method = args.solution_method
    P = args.P
    if solution_method not in ['milp', 'drwsc', 'drwsc_dwave']:
        raise ValueError('solution method must be either milp, drwsc, or drwsc_dwave')

    #load example
    print('loading example ', example_string)

    if '.pickle' ==example_string[-7:]:
        example_string=example_string[:-7]
    example = load_example(example_string)
    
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

