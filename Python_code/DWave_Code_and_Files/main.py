import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import networkx as nx
import itertools
import pyomo
import pandas as pd

# my files
import utils
import generate_constraints_milp_DRFSMARPTWCC as gen_constr
import generate_objective_milp_DRFSMARPTWCC as gen_obj
import generate_routes as gen_routes
import solve_milp
import build_sets
import solve_demand_robust_weighted_set_cover as solve_drwsc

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

def solve_example_drwsc(example):                                                                                     
    time_tables = []
    distance_matrices = []
    scenario_agent_types_routes_dict={}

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

    # BuildSets 
    # generate route sets
    route_set_instances_agent_type_dict = build_sets.get_route_set_instances_for_all_types(time_tables, all_types, scenario_agent_types_routes_dict)  


    # SolveDRWSC
    S_sets_tuples = solve_drwsc.convert_to_S_sets(route_set_instances_agent_type_dict)
    universe, entry_to_id_dict, id_to_entry_dict, scenario_ix_to_set_dict = build_sets.generate_U(time_tables)
    S_sets = [atuple[0] for atuple in S_sets_tuples]
    model = utils.setup_model_demand_robust_weighted_set_cover_2_2(S_sets, universe, time_tables, entry_to_id_dict)
    result = solve_drwsc.solve_demand_robust_weighted_set_cover(model)
    print(result)

    # To recover the solution
    # first stage purchases:
    for k in range(1+model.num_scenarios):
        # indices are k, s
        for s in range(model.num_sets):
            if model.x[k,s].value==1.0:
                print('k,s',(k,s))
                agent_type_s = S_sets_tuples[s][1].agent_type
                if k==0:
                    print(' set s=',s, ' purchased in first stage(k=',k,'), agent type', agent_type_s)
                else:
                    print(' set s=',s, ' was purchased for scenario k=',k, ' agent type', agent_type_s)
    #                 print('\t set s=', s, ' corresponds to ')
    return model, result

def solve_example_MILP(example):
    time_tables = []
    distance_matrices = []
    
    # GenerateRoutes
    for scenario_ix, scenario in example.scenarios_dict.items():                                                      
        time_table = scenario.time_table                                                                              
        distance_matrix = scenario.distance_matrix                                                                    
                                                                                                                      
        time_tables.append(time_table)                                                                                
        distance_matrices.append(distance_matrix)
        
    T = example.T
    P = example.P
    
    model = utils.setup_model_milp_DRFSMARPTWCC(time_tables, distance_matrices, T, P)
    model = gen_constr.generate_constraints(model)
    model = gen_obj.generate_objective(model)
    print('finished generating constraints')
    # solver = pyomo.opt.SolverFactory('cbc')
    # solver = pyomo.opt.SolverFactory('gurobi')
    solver = pyomo.opt.SolverFactory('glpk')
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



