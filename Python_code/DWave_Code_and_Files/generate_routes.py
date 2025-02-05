import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import networkx as nx
import itertools
import pandas as pd

# my files
import utils

printing_flag=False
def compute_wait_time(prev_loc, loc, b_new_ir, b_new_ir_next, compatible_time_table, distance_matrix):

    s_ir = compatible_time_table.loc[prev_loc].s_i
    d_ij = distance_matrix[prev_loc, loc]
    
    second_arg =  b_new_ir + s_ir + d_ij
    
    wait_time_ir_next = b_new_ir_next - second_arg
    return wait_time_ir_next

def get_least_compatibility_customers(time_table):
    a = [sum(val) for val in time_table.type.values]
    min_value = min(a)
    least_compatibility_customers = [i for i, x in zip(list(time_table.index), a) if x == min_value]
    return least_compatibility_customers

def get_compatible_time_table(agent_type, time_table):
    df = time_table
    nrows, ncols = df.shape
    indices_to_keep = []
    for ix in range(nrows):
        if df.loc[ix].type[agent_type]==1.0:
            indices_to_keep.append(ix)
    compatible_time_table = df.filter(items = indices_to_keep, axis=0)
    return compatible_time_table

def get_distance_matrix_from_model(model):
    distance_matrix = pd.DataFrame(utils.extract_values_into_matrix(model.distance_matrix, model.num_nodes + 1, model.num_nodes + 1))
    return distance_matrix

def get_initial_feasible_route(compatible_time_table, routed_compatible_customers, num_entries, compatibility_heuristic=False):
    assert(0 not in routed_compatible_customers)
    # pick entry with earliest deadline 
    # recall that the contents of a "route" are the unique identifiers (indices) from the compatible_time_table.  They don't refer to vertices/nodes in transformed graph.  This is because there may be multiple entries for the same arc in the time table.
    filtered_time_table = compatible_time_table.loc[~compatible_time_table.index.isin(routed_compatible_customers)]
    filtered_no_depot_time_table = filtered_time_table.loc[~filtered_time_table.index.isin([0])]
    if len(filtered_no_depot_time_table)==0:
        raise ValueError('Something is wrong - length of filtered_no_depot_time_table is 0')
    # if using compatibility heuristic, then get least_compatibility customers, and then pick the one with earliest deadline.
    if compatibility_heuristic:
      # check for entries in compatible_time_table with least compatibility
      least_compatibility_customers = get_least_compatibility_customers(filtered_no_depot_time_table)
      # filter the time_table in place to get ONLY least_compatibility_customers, before we pick earliest deadline
      filtered_no_depot_time_table = filtered_no_depot_time_table.loc[least_compatibility_customers]
    ix_first_deadline = filtered_no_depot_time_table['l_i'].idxmin()
    # return the route, and also the customer we just inserted most recently
    return [0, ix_first_deadline, num_entries-1], ix_first_deadline


def generate_route(agent_type, routed_compatible_customers, compatible_time_table, distance_matrix, num_entries, compatibility_heuristic=False, phi=None, rho=None):
    initial_feasible_route, ix_first_deadline = get_initial_feasible_route(compatible_time_table, routed_compatible_customers, num_entries, compatibility_heuristic)
    service_start_times = get_initial_service_start_times(initial_feasible_route, compatible_time_table, distance_matrix)
    curr_route = initial_feasible_route
    STOP = False
    no_feasible_insertion = True
    while not STOP:
        curr_route, min_objective, no_feasible_insertion = get_best_insertion(curr_route, service_start_times, compatible_time_table, distance_matrix, routed_compatible_customers, compatibility_heuristic, phi, rho)
        service_start_times = get_initial_service_start_times(curr_route, compatible_time_table, distance_matrix)

        curr_customers = list(filter(lambda a: a != 0 and a!= num_entries-1, curr_route))
        compatible_customers = list(filter(lambda a: a != 0 and a!= num_entries-1, list(compatible_time_table.index)))
        curr_routed_compatible_customers = list(set(routed_compatible_customers + curr_customers))
    
        if len(curr_routed_compatible_customers) == len(compatible_customers):
            STOP = True
        if no_feasible_insertion:
            STOP = True
        else:
            if printing_flag:
                print('\n Best feasible insertion made, and new route is ', curr_route)
        
    return agent_type, curr_route, service_start_times, routed_compatible_customers


def get_best_insertion(curr_route, service_start_times, compatible_time_table, distance_matrix, routed_compatible_customers, compatibility_heuristic=False, phi=None, rho=None):
    route = curr_route
    routed_customers = list(set(routed_compatible_customers + curr_route))
    min_customer_obj = np.inf 
    min_customer_and_objective_val_dict = {}
    # for each unrouted, compatible customer, find best insertion location in curr_route
    no_feasible_insertion = True
    for b,loc in enumerate(compatible_time_table.index):
        if loc in routed_customers:
            continue
        # The key in the dictionary is (customer,ix): e.g. (3,2) means inserting customer 3 before ix=2
        new_route_and_objective_val_dict, min_key, min_objective = find_best_insertion_location(loc, route, service_start_times, compatible_time_table, distance_matrix, compatibility_heuristic, phi, rho)
        # This is so that we at least have a placeholder for min_obj_key
        if b==0:
          min_obj_key=min_key
        if len(new_route_and_objective_val_dict)!=0:
            no_feasible_insertion = False
            # min_key is a tuple of (loc, ix)
            (new_route, min_objective) = new_route_and_objective_val_dict[min_key]
            min_customer_and_objective_val_dict[min_key] = (new_route, min_objective)
            
            if min_objective <= min_customer_obj:
                min_customer = loc
                min_obj_key = min_key
                min_customer_obj = min_objective
                
    if no_feasible_insertion:
        if printing_flag:
            print('No feasible insertions left to be made! Returning current route')
        new_route = curr_route
        return new_route, min_customer_obj, no_feasible_insertion    
    (new_route, min_objective) = min_customer_and_objective_val_dict[min_obj_key]

    return new_route, min_objective, no_feasible_insertion
  

def get_initial_service_start_times(route, compatible_time_table, distance_matrix, ix=None):
    # *This assumes that the route is time-feasible*
    # (i.e. we don't check for feasibility here)
    service_start_times = []
    for ix,loc in enumerate(route):
        if ix == 0:
            service_start_times.append(0)
        else:
            first_arg = compatible_time_table.loc[loc].e_i
            
            prev_loc = route[ix - 1]
            b_i = service_start_times[ix - 1]
            s_i = compatible_time_table.loc[prev_loc].s_i
            d_ij = distance_matrix[prev_loc, loc]

            second_arg = b_i + s_i + d_ij
            service_start_times.append(max(first_arg, second_arg))

    return service_start_times

def compute_b_i(prev_loc, loc, ix, service_start_times, compatible_time_table, distance_matrix, b_u=None):
    # b_i is when we start service time at entry "loc"
    # ix is the index in the route (of original route before inserting the proposed customer)
    # prev_loc is the entry corresponding to the previous customer in the route
    # use b_u when computing b_new_ip, the new service time after customer was inserted
    entry = compatible_time_table.loc[loc]
    first_arg = entry.e_i
    if b_u:
        # here we do NOT use the service_start_times
        b_i = b_u
        s_i = compatible_time_table.loc[prev_loc].s_i
    else:
        # here we use the service_start_times
        b_i = service_start_times[ix - 1]
        s_i = compatible_time_table.loc[prev_loc].s_i
    d_ij = distance_matrix[prev_loc, loc]
    second_arg =  b_i + s_i + d_ij
    return max(first_arg, second_arg)

def find_best_insertion_location(loc, route, service_start_times, compatible_time_table, distance_matrix, compatibility_heuristic=False, phi=None, rho=None):
    # this algorithm is from: http://www-labs.iro.umontreal.ca/~dift6751/paper_solomon.pdf 
    # loc is the *label* of the customer we are inserting 
    # we are finding the best location in "route" to insert "loc" given the current "service_times"
    entry = compatible_time_table.loc[loc]
    # entry is a pd.Series, which is a row from the time_table dataframe
    route_length = len(route)
    new_route_and_objective_val_dict = {}
    # for now, do enumeration
    min_objective = np.inf
    no_feasible_insertions = True
    for ix in range(1, route_length):
        # ix = position in the route.  route[ix] is the "loc" for the customer at that position.
        # we insert customer "loc" BEFORE "ix".
        # In the paper above, "p-1" is analogous to "loc", and "ix" is analogous to "p"
        # compute b_u for new entry
        prev_loc = route[ix - 1]
        b_u = compute_b_i(prev_loc, loc, ix, service_start_times, compatible_time_table, distance_matrix)

        if b_u > compatible_time_table.loc[loc].l_i:
            if printing_flag:
                print('service start time is infeasible.  cannot insert customer ', loc, ' before customer ', route[ix], ' at ix ', ix, ' in route ', route)
            # service start time is infeasible
            continue

        # compute PF for "ix", (i.e. "p" in the paper referenced above)
        b_new_ip = compute_b_i(loc, route[ix], ix, service_start_times, compatible_time_table, distance_matrix, b_u=b_u)
        # b_old_ip is the old service start time, before insertion
        b_old_ip = service_start_times[ix]

        PF_ip = b_new_ip - b_old_ip
        # check if insertion is feasible - if so, no need to check Lemma 1.1
        if PF_ip < 0:
            if printing_flag:
                print('feasible - NO need to check Lemma 1.1')
            # compute objective for inserting loc before ix
            new_route = route[:ix] + [loc] + route[ix:]
            objective = compute_objective(loc, ix, new_route, service_start_times, compatible_time_table, b_u, b_new_ip, b_old_ip, compatibility_heuristic, phi, rho)
            new_route_and_objective_val_dict[(loc, ix)] = (new_route, objective)
            no_feasible_insertions = False
            if objective <= min_objective:
                min_objective = objective
                min_key = (loc, ix)

        else:
            # check lemma 1.1 in paper referenced above.
            is_time_feasible = is_feasible_for_remaining_route(loc, ix, route, service_start_times, compatible_time_table, distance_matrix, b_new_ip, PF_ip)
            if is_time_feasible:
                if printing_flag:
                    print(' This insertion is feasible!  Inserting customer ', loc, ' before customer ', route[ix], ' at ix ', ix ,' in route ', route)
                new_route = route[:ix] + [loc] + route[ix:]
                objective = compute_objective(loc, ix, new_route, service_start_times, compatible_time_table, b_u, b_new_ip, b_old_ip, compatibility_heuristic, phi, rho)
                if objective <= min_objective:
                    min_objective = objective
                    min_key = (loc, ix)

                no_feasible_insertions = False
                new_route_and_objective_val_dict[(loc, ix)] = (new_route, objective)
            else:
                if printing_flag:
                    print('Inserting customer ', loc, ' before customer ', route[ix], ' at ix ', ix ,' in route ', route, ' is INFEASIBLE.')

    if no_feasible_insertions:
        if printing_flag:
            print('No feasible insertions found.')
        min_key=() 
    try:
        return new_route_and_objective_val_dict, min_key, min_objective
    except:
        import pdb
        pdb.set_trace()

def is_feasible_for_remaining_route(loc, ix, route, service_start_times, compatible_time_table, distance_matrix, b_new_ip, PF_ip):
    route_length = len(route)
    b_new_ir = b_new_ip
    PF_ir = PF_ip

    # First check if the customer immediately after is still feasible:
    if b_new_ir > compatible_time_table.loc[route[ix]].l_i:
        return False
    for r in range(ix, route_length-1):
        # b_i is when we start service time at entry "loc"
        # ix is the index in the route (of original route before inserting the proposed customer)
        # prev_loc is the entry corresponding to the previous customer in the route

        # we compute the Push Forward for r+1 (i.e. the customer AFTER "r").  r runs from p to m-1. 
        # compute b_new_ir based on previous r
        
        prev_loc = route[r]
        loc = route[r+1]
        b_new_ir_next = compute_b_i(prev_loc, loc, r, service_start_times, compatible_time_table, distance_matrix, b_u=b_new_ir)
        
        b_ir = b_new_ip
        w_ir_next = compute_wait_time(prev_loc, loc, b_new_ir, b_new_ir_next, compatible_time_table, distance_matrix)
        PF_ir_next = max(0, PF_ir - w_ir_next)
        
        l_ir_next = compatible_time_table.loc[loc].l_i
        #if PF_ir_next + b_new_ir_next > l_ir_next:
        if b_new_ir_next > l_ir_next:  # This is same as PF_ir_next + b_old_ir_next > l_ir_next
            return False
        
        # set b_new_ir and PF_ir
        b_new_ir = b_new_ir_next
        PF_ir = PF_ir_next
        
    return True

def compute_compatibility_objective(loc, ix, new_route, service_start_times, compatible_time_table, b_u, b_new_ip, b_old_ip):
    # How many types is customer "ix" compatible with?
    num_compatible_types = sum(compatible_time_table.loc[loc].type)
    return -1*(1/num_compatible_types)

def compute_urgency_objective(loc, ix, new_route, service_start_times, compatible_time_table, b_u, b_new_ip, b_old_ip, phi=None):
    # c_12:  How much was customer following inserted customer, delayed?
    # new service time for customer at "ix" now that "loc" was inserted
    new_service_start_time = b_new_ip
    # old service time for customer at "ix" before "loc" was inserted
    old_service_start_time = b_old_ip
    c_12 = new_service_start_time - old_service_start_time

    # c_13: By inserting customer here, how close are we to the end of the inserted customer's time window?
    # end of time window for inserted customer
    end_of_window_for_inserted_customer = compatible_time_table.loc[loc].l_i
    # old service time for customer at "ix" before "loc" was inserted
    service_start_time_of_inserted_customer = b_u
    c_13 = end_of_window_for_inserted_customer - service_start_time_of_inserted_customer
    # when phi=1.0 Example 2-2-5-Mixed does not achieve optimal objective value of 2.0 but when phi=0.5 it does.
    # when phi=0.5 Example 2-4-5-Mixed does not achieve optimal objective value of 2.0 but when phi=1.0 it does.
    if phi==None:
        phi=1.0
    objective = (1-phi)*c_12 + phi*c_13
    
    return objective

def compute_objective(loc, ix, new_route, service_start_times, compatible_time_table, b_u, b_new_ip, b_old_ip, compatibility_heuristic=False, phi=None, rho=None):
    urgency_objective = compute_urgency_objective(loc, ix, new_route, service_start_times, compatible_time_table, b_u, b_new_ip, b_old_ip, phi)  
    if compatibility_heuristic:
        compatibility_objective = compute_compatibility_objective(loc, ix, new_route, service_start_times, compatible_time_table, b_u, b_new_ip, b_old_ip)  
    else:
        compatibility_objective = 0
    # introducing rho to compute tradeoff between time windows and compatibility 
    if rho==None:
        rho = 0.5
    objective = (1 - rho)*urgency_objective + rho*compatibility_objective
    return objective

def detect_no_compatibilities(agent_type, time_table):
    if any([time_table.loc[ix].type[agent_type] for ix in range(len(time_table)) if ix not in [0,len(time_table)-1]]):
        return False
    else:
        return True

def get_routed_compatible_customers(agent_type, routed_customers, compatible_time_table):
    # out of the routed_customers, find which ones are compatible
    routed_compatible_customers_df = compatible_time_table.loc[[elm for elm in routed_customers if elm in list(compatible_time_table.index)]]
    routed_compatible_customers = list(routed_compatible_customers_df.index)
    return routed_compatible_customers

def generate_all_routes_agent_type(agent_type, time_table, distance_matrix, routed_customers, num_entries, compatibility_heuristic=False, phi=None, rho=None, all_types=False):
    if detect_no_compatibilities(agent_type, time_table):
        all_routes_service_times_tuples = [([], [])]
        return all_routes_service_times_tuples, []
    all_routes_service_times_tuples = []
    if all_types:
        compatible_time_table = time_table
    else:
        compatible_time_table = get_compatible_time_table(agent_type, time_table)
    routed_compatible_customers = get_routed_compatible_customers(agent_type, routed_customers, compatible_time_table)
    STOP = False
    # check if this agent type isn't compatible with any of the customers, in which case, return empty route and empty service times.
    while not STOP:
        agent_type, curr_route, service_start_times, routed_compatible_customers = generate_route(agent_type, routed_compatible_customers, compatible_time_table, distance_matrix, num_entries, compatibility_heuristic, phi, rho)
        # this is the ONLY place where we should update routed_compatible_customers
        curr_customers = list(filter(lambda a: a != 0 and a!= len(time_table)-1, curr_route))
        routed_compatible_customers = routed_compatible_customers + curr_customers
        all_routes_service_times_tuples.append((curr_route, service_start_times))

        curr_customers = list(filter(lambda a: a != 0 and a!= len(time_table)-1, curr_route))
        compatible_customers = list(filter(lambda a: a != 0 and a!= len(time_table)-1, list(compatible_time_table.index)))
        curr_routed_compatible_customers = list(set(routed_compatible_customers + curr_customers))

        if len(curr_routed_compatible_customers) == len(compatible_customers):
            STOP = True
                
    return all_routes_service_times_tuples, routed_compatible_customers

def extract_routes_only(agent_types_routes_service_times_dict):
    agent_types_routes_dict = {}
    for key in agent_types_routes_service_times_dict.keys():
        routes_service_times_tuples = agent_types_routes_service_times_dict[key]
        routes_only = [atuple[0] for atuple in routes_service_times_tuples]
        agent_types_routes_dict[key] = routes_only 
    return agent_types_routes_dict

# Entry point for GenerateRoutes Module
def generate_routes_for_all_agent_types(all_types, time_table, distance_matrix, compatibility_heuristic=False, phi=None, rho=None):
    # e.g. all_types = [0,1]
    # model = utils.setup_model_nominal()
    # time_table = utils.get_time_table_from_model(model)
    # time_table contains original and final depot, so total number of entries is number of customers + 2
    num_entries = len(time_table) 
    routed_customers = []
    agent_types_routes_dict = {}
    for agent_type in all_types:
        if compatibility_heuristic:
            routed_customers = []
        all_routes_service_times_tuples, routed_compatible_customers = generate_all_routes_agent_type(agent_type, time_table, distance_matrix, routed_customers, num_entries, compatibility_heuristic, phi, rho)
        routed_customers.extend(routed_compatible_customers)
        routed_customers = list(set(routed_customers))
        all_routes = [atuple[0] for atuple in all_routes_service_times_tuples]
        service_times = [atuple[1] for atuple in all_routes_service_times_tuples]
        if printing_flag:
            print('for agent_type = ', agent_type, ' all_routes=', all_routes)
        agent_types_routes_dict[agent_type] = all_routes_service_times_tuples
        if len(routed_customers)==len(time_table)-2 and not compatibility_heuristic:
          break
    return agent_types_routes_dict

# make sure service times are within windows
def check_service_times(route, service_start_times, demand_service_df):
    if not all([route[0]==0, route[-1]==0]):
        raise ValueError('route must start and end with depot')
    customers = route[1:-1]
    service_start_times_wo_depot = service_start_times[1:]
    for ix,loc in enumerate(customers):
        service_time = service_start_times_wo_depot[ix]
        if not all([service_time <= demand_service_df.loc[loc].l_i, service_time >= demand_service_df.loc[loc].e_i]):
            print('service time is not in the time window for customer ', loc)
    return True

def check_all_service_times(all_routes_service_times_tuples, demand_service_df, service_start_times):
    for route_ix in range(len(all_routes_service_times_tuples)):
        route = all_routes_service_times_tuples[route_ix][0]
        service_start_times = all_routes_service_times_tuples[route_ix][1]
        if not check_service_times(route, service_start_times, df):
            print('route ', route_ix, ' does not have feasible service times')
    print('service times all passed')

def check_tour_length(route, service_start_times, travel_times):
    tt_0i=travel_times[0,route[1]]
    depot_departure_time = service_start_times[1] - tt_0i
    depot_arrival_time = service_start_times[-1]
    tour_length = depot_arrival_time - depot_departure_time
    if tour_length >= 360:
        print('This route failed: ', route)
        print('service times are ', service_start_times)
        print('tour length is ', tour_length)
        return False
    print('this route passed:', route)
    return True 

def check_all_tour_lengths(all_routes_service_times_tuples, service_start_times, travel_times):
    for route_ix in range(len(all_routes_service_times_tuples)):
        route = all_routes_service_times_tuples[route_ix][0]
        service_start_times = all_routes_service_times_tuples[route_ix][1]
        if not check_tour_length(route, service_start_times, travel_times):
            print('route ', route_ix, ' exceeds max tour length')
    print('tour length passed')

def sanity_check(all_routes_service_times_tuples, service_start_times, demand_service_df, distance_matrix, travel_times):
     check_all_service_times(all_routes_service_times_tuples, demand_service_df, service_start_times)
     check_all_tour_lengths(all_routes_service_times_tuples, service_start_times, travel_times)
     
