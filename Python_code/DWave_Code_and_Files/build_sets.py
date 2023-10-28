#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import networkx as nx
import itertools
import pandas as pd
import generate_constraints_demand_robust_weighted_set_cover as gen_constr
import generate_objective_demand_robust_weighted_set_cover as gen_obj


class RouteSet():
    # This is notated by S_t_l
    # To create one of these using the output from GenerateRoutes, we need:
    #   1) The agent_type
    #   2) A set of tuples for each scenario:  (scenario_ix, route).  Route can be empty.
    # That gives us enough information to convert S_t_l into a set S in DRWSC
    
    def __init__(self, agent_type, scenario_ix_route_tuples):
    #def __init__(self, agent_type, route, service_start_time):
        # scenario_ix_route_tuples must be a list of tuples: [(0, [0,1,0]), (1, [0,3,0])].  Each scenario must be represented.
        self.agent_type = agent_type
        self.scenario_ix_route_tuples_dict = dict(scenario_ix_route_tuples)
        self.S_t_l = None # this gets filled in later
#         self.service_start_time = service_start_time

# elements in the universe "U" are each tuple: (scenario_ix, row_index)
def generate_U(time_tables, agent_type=None):
    universe = []
    entry_to_id_dict = {}
    id_to_entry_dict = {}
    id_counter = 0 
    
    scenario_ix_to_set_dict = {}
    for tt_ix, tt in enumerate(time_tables):
        curr_scenario_set = []
        for index, row in tt.iterrows():
            # add entry in time table to dictionary, and give it an id
            entry_to_id_dict[(tt_ix, index)] = id_counter
            id_to_entry_dict[id_counter] = (tt_ix, index)
            if agent_type!=None:
                if row.type[agent_type]==1.0:
                    universe.append(id_counter)
            else:
                universe.append(id_counter)
            
            # create scenario_sets too
            curr_scenario_set.append(id_counter)
            
            # increment the counter
            id_counter += 1

        scenario_ix_to_set_dict[tt_ix] = curr_scenario_set
    return universe, entry_to_id_dict, id_to_entry_dict, scenario_ix_to_set_dict

# create route set S_t_l for consumption by DRWSC.  Takes as input a RouteSet *object* and adds the attribute S_t_l, the set to be used in DRWSC.
def create_route_set(route_set_instance, entry_to_id_dict, time_tables):
    S_t_l = []
    scenario_ix_route_tuples_dict = route_set_instance.scenario_ix_route_tuples_dict
    for scenario_ix, tt in enumerate(time_tables):
        curr_route = scenario_ix_route_tuples_dict[scenario_ix]
        for elm in curr_route:
            identifier = entry_to_id_dict[(scenario_ix, elm)]
            S_t_l.append(identifier)
    # *Remove duplicates* for the depot (since we visit the depot twice in every route)
    route_set_instance.S_t_l = list(set(S_t_l))
    return route_set_instance
            

def get_route(agent_type, scenario_ix, agent_types_routes_dict, route_id_list, uncovered_entries, entry_to_id_dict):
    # pick one of the routes that is NOT in the route_id_list, unless all routes are already in route_id_list
    if agent_type in agent_types_routes_dict.keys():
      routes = agent_types_routes_dict[agent_type]
    else:
      return [], {}
    route_max_coverage = routes[0]
    max_coverage_len = 0
    max_coverage = {}
    # find which route maximizes coverage.
    for route_ix, route in enumerate(routes):
        try:
          covered_entries = set([entry_to_id_dict[(scenario_ix, elm)] for elm in route])
        except:
          import pdb
          pdb.set_trace()
        coverage = set(uncovered_entries).intersection(covered_entries)
        if len(coverage) > max_coverage_len:
            route_max_coverage = route
            #route_ix_max_coverage = route_ix
            max_coverage_len = len(coverage)
            max_coverage = coverage
    # if all of the route_ix are already in the route_indices_list, arbitrarily return the first one
    return route_max_coverage, max_coverage


def generate_scenario_ix_route_tuples(agent_type, scenario_agent_types_routes_dict, entry_to_id_dict, uncovered_entries):
    # for each scenario, pick exactly *one* route to put in scenario_ix_route_tuples, and add the entries in that route to "covered_entries"
    scenario_ix_route_tuples = []
    route_id_list = []
    covered_entries = []  # entries covered in *this* set of scenario_ix_route_tuples
    for scenario_ix in scenario_agent_types_routes_dict.keys():
        agent_types_routes_dict = scenario_agent_types_routes_dict[scenario_ix]

        route_max_coverage,  max_coverage = get_route(agent_type, scenario_ix, agent_types_routes_dict, route_id_list, uncovered_entries, entry_to_id_dict)
        scenario_ix_route_tuples.append((scenario_ix, route_max_coverage))
        #route_id_list.append((agent_type, scenario_ix, route_ix))

        covered_entries.extend(list(max_coverage))
   
    # we update "uncovered_entries" later after we return from this method 
    return scenario_ix_route_tuples, covered_entries

def get_route_set_instances(agent_type, scenario_agent_types_routes_dict, compatible_universe, entry_to_id_dict, time_tables):
    # generate_scenario_ix_route_tuples needs to know which entries haven't been covered yet.
    route_set_instances = []
    STOP = False
    uncovered_entries = compatible_universe
    covered_entries = []
    #import pdb
    #pdb.set_trace()
    while not STOP:
        scenario_ix_route_tuples, new_covered_entries = generate_scenario_ix_route_tuples(agent_type, scenario_agent_types_routes_dict, entry_to_id_dict, uncovered_entries)
        uncovered_entries = list(filter(lambda elm: elm not in new_covered_entries, uncovered_entries))
        if len(uncovered_entries)==0:
            STOP = True
        # No need to create route_set_instance if no new routes were generated.
        if new_covered_entries == []:
          break
        else: 
          # create route set and add it to the list
          route_set_instance = RouteSet(agent_type, scenario_ix_route_tuples)
          route_set_instance = create_route_set(route_set_instance, entry_to_id_dict, time_tables)
          route_set_instances.append(route_set_instance)
          covered_entries.extend(new_covered_entries)

    return route_set_instances, covered_entries

# Entry point for BuildSets module
def get_route_set_instances_for_all_types(time_tables, agent_types, scenario_agent_types_routes_dict, compatibility_heuristic=False):
    route_set_instances_agent_type_dict = {}
    all_covered_entries = []
    for agent_type in agent_types:
        #import pdb
        #pdb.set_trace()
        compatible_universe, entry_to_id_dict, id_to_entry_dict, scenario_ix_to_set_dict = generate_U(time_tables, agent_type=agent_type)
       
        # some elements in the compatible universe might have been covered by other types, so we remove them since they need not get covered again. 
        if not compatibility_heuristic:
            compatible_universe = list(filter(lambda elm: elm not in all_covered_entries, compatible_universe))
        route_set_instances_agent_type, covered_entries = get_route_set_instances(agent_type, scenario_agent_types_routes_dict, compatible_universe, entry_to_id_dict, time_tables)
        route_set_instances_agent_type_dict[agent_type] = route_set_instances_agent_type

        all_covered_entries.extend(covered_entries)
    return route_set_instances_agent_type_dict


