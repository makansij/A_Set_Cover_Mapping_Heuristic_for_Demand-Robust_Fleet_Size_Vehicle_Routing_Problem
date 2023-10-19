import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import networkx as nx
import itertools
import pandas as pd

# my files
import utils
import generate_routes as gen_routes
import build_sets
import solve_demand_robust_weighted_set_cover as solve_drwsc

all_types=[0,1,2,3]                                                                                          
time_tables = []
distance_matrices = []
scenarios=[0]
scenario_agent_types_routes_dict={}

# GenerateRoutes 
for scenario_ix in scenarios:
#     time_table, distance_matrix = eval('utils.get_time_table_from_model_scenario_'+str(scenario_ix)+'()')
    time_table, distance_matrix = eval('utils.get_time_table_example_2_4_scenario_'+str(scenario_ix)+'()')
    time_tables.append(time_table)
    distance_matrices.append(distance_matrix)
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

