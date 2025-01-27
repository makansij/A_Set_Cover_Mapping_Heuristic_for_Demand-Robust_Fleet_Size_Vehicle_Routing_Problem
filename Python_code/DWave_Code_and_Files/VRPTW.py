import numpy as np

# Helper function to calculate the cost of inserting a customer
def calculate_insertion_cost(route, customer, dist_matrix, time_windows, service_times):
    best_cost = float('inf')
    best_position = None
    for i in range(1, len(route)):
        prev_node = route[i - 1]
        next_node = route[i]

        # Travel times and penalties for inserting the customer
        # travel_cost = the amount of additional distance we would need to cover, if we inserted the customer between 
        #....prev_node and next_node.
        travel_cost = (
            dist_matrix[prev_node][customer] +
            dist_matrix[customer][next_node] -
            dist_matrix[prev_node][next_node]
        )

        # Time feasibility check for insertion
        arrival_time = max(time_windows[prev_node][0] + service_times[prev_node], time_windows[customer][0])
        if arrival_time <= time_windows[customer][1]:
            cost = travel_cost
            if cost < best_cost:
                best_cost = cost
                best_position = i

    return best_position, best_cost

# Function to build routes using insertion heuristics
def solomon_insertion_heuristic_multiple_routes(dist_matrix, time_windows, service_times):
    print('solve using solomon_insertion_heuristic_multiple_routes')
    num_locations = len(dist_matrix)
    customers = list(range(1, num_locations-1))
    depot = 0
    unvisited = set(customers)
    routes = []

    while unvisited:
        current_route = [depot]
        current_time = time_windows[depot][0]
        current_location = depot

        while unvisited:
            best_customer = None
            best_increase = float('inf')

            for customer in sorted(unvisited):  # Sort for deterministic behavior
                travel_time = dist_matrix[current_location][customer]
                arrival_time = current_time + travel_time

                # Check if arrival is within time window
                if arrival_time <= time_windows[customer][1]:
                    waiting_time = max(0, time_windows[customer][0] - arrival_time)
                    additional_cost = travel_time + waiting_time

                    # Check if this is the best (lowest cost) insertion
                    if additional_cost < best_increase:
                        best_customer = customer
                        best_increase = additional_cost

            if best_customer is not None:
                # Update route with the best customer
                unvisited.remove(best_customer)
                current_route.append(best_customer)

                travel_time = dist_matrix[current_location][best_customer]
                arrival_time = current_time + travel_time

                # Update current time (including waiting and service time)
                current_time = max(arrival_time, time_windows[best_customer][0]) + service_times[best_customer]
                current_location = best_customer
            else:
                # No feasible customer can be added to this route
                break

        # Complete the route by returning to the depot
        current_route.append(depot)
        travel_time_to_depot = dist_matrix[current_location][depot]
        arrival_time_at_depot = current_time + travel_time_to_depot

        # Ensure the route finishes within the depot's time window
        if arrival_time_at_depot <= time_windows[depot][1]:
            routes.append(current_route)
        else:
            print(f"Warning: Route {current_route} is infeasible due to depot time window.")

    return routes


# Function to calculate total cost of the routes
def calculate_total_cost(routes, dist_matrix):
    total_cost = 0
    for route in routes:
        route_cost = sum(dist_matrix[route[i]][route[i + 1]] for i in range(len(route) - 1))
        total_cost += route_cost
        print(f"Route: {route} | Cost: {route_cost}")
    return total_cost

#### =========== Simulated Annealing ================

import numpy as np
import random
import math

# Parameters for Simulated Annealing
initial_temperature = 1000
cooling_rate = 0.995
stopping_temperature = 1
penalty_factor = 100  # Penalty for violating time windows

def calculate_cost(routes, distance_matrix):
    """
    Calculate the total cost of the given routes.
    
    Args:
        routes (list of lists): List of routes, where each route is a list of customer indices.
        distance_matrix (2D list): Matrix of distances between customers.
        
    Returns:
        float: Total cost of the routes.
    """
    total_cost = 0
    for route in routes:
        if len(route) > 0:
            # Add cost from the depot to the first customer
            total_cost += distance_matrix[0][route[0]]
            
            # Add cost between customers in the route
            for i in range(len(route) - 1):
                total_cost += distance_matrix[route[i]][route[i + 1]]
            
            # Add cost from the last customer back to the depot
            total_cost += distance_matrix[route[-1]][0]
    
    return total_cost

# ======= If we accept infeasible solutions ==========
def calculate_route_cost(route, dist_matrix, time_windows, service_times):
    total_cost = 0
    time = 0
    penalty = 0

    for i in range(len(route) - 1):
        from_node = route[i]
        to_node = route[i + 1]
        travel_time = dist_matrix[from_node][to_node]

        time += travel_time
        if time < time_windows[to_node][0]:  # Early arrival, wait until open
            time = time_windows[to_node][0]
        elif time > time_windows[to_node][1]:  # Late arrival, incur penalty
            penalty += (time - time_windows[to_node][1])

        time += service_times[to_node]
        total_cost += travel_time

    return total_cost + penalty_factor * penalty

# Generate initial solution using insertion heuristic
def generate_initial_solution(dist_matrix, time_windows, service_times):
    initial_routes = solomon_insertion_heuristic_multiple_routes(dist_matrix, time_windows, service_times)
    return initial_routes
    
# Generate a neighbor by swapping two customers
def generate_neighbor(route):
    new_route = route[:]
    i, j = random.sample(range(1, num_customers + 1), 2)  # Avoid depot swap
    new_route[i], new_route[j] = new_route[j], new_route[i]
    return new_route

def generate_feasible_neighbor(current_solution, dist_matrix, time_windows, service_times):
    new_sol_flag = False
    # Generate a new neighbor solution by swapping two customers
    new_solution = current_solution.copy()
    i, j = random.sample(range(1, len(new_solution) - 1), 2)  # Randomly select two customers to swap
    # Swap customers
    new_solution[i], new_solution[j] = new_solution[j], new_solution[i]
    
    # Check if the new solution respects the time windows and service times
    if not is_feasible(new_solution, dist_matrix, time_windows, service_times):
        return None  # Reject the neighbor if infeasible
    return new_solution

def is_feasible(solution, dist_matrix, time_windows, service_times):
    """
    Check if a given solution (route) is feasible under time window constraints.
    """
    current_time = 0  # Time when the vehicle starts at depot
    for i in range(1, len(solution) - 1):
        prev_customer = solution[i - 1]
        curr_customer = solution[i]
        
        # Calculate travel time and arrival time
        travel_time = dist_matrix[prev_customer][curr_customer]
        arrival_time = current_time + travel_time 
        # Check if the customer arrives within the time window
        if arrival_time > time_windows[curr_customer][1]:  # Time window violation
            #print('time windows were violated for customer i=',i, ' in route ', solution, '- infeasible')
            return False
        
        # Update current time, ensuring it is within the start of the time window
        current_time = max(arrival_time, time_windows[curr_customer][0]) + service_times[curr_customer]    
    return True

def calculate_cost_multi(solution, dist_matrix):
    """Calculate the total travel cost (distance) of a multi-vehicle solution."""
    total_cost = calculate_cost(solution, dist_matrix)  # Use the single-route cost function
    return total_cost

def is_feasible_multi(solution, dist_matrix, time_windows, service_times):
    """Check feasibility for a multi-route solution."""
    num_customers = len(service_times) - 2
    
    # Check if all customers are visited exactly once
    visited_customers = set()
    
    for route in solution:
        for customer in route[1:-1]:  # Skip the depot (first and last elements)
            visited_customers.add(customer)
    
    if len(visited_customers) != num_customers:
        #print('not all customers are visited - infeasible')
        return False  # If not all customers are visited, the solution is not feasible
    
    # Check the feasibility of each route (time windows and service times)
    for route in solution:
        if not is_feasible(route, dist_matrix, time_windows, service_times):
            return False
    
    return True

def move_customer(route_1, route_2, dist_matrix, time_windows, service_times, new_routes, route_1_idx):
    """
    Moves a customer from route_1 to route_2 if feasible.

    Parameters:
        route_1 (list): The route to move a customer from.
        route_2 (list): The route to move a customer to.
        dist_matrix (list of lists): The distance matrix.
        time_windows (list of tuples): Time windows for each location.
        service_times (list): Service times for each location.
        new_routes (list of lists): The current solution represented as a list of routes.
        route_1_idx (int): Index of route_1 in new_routes.

    Returns:
        bool: True if a customer was moved, False otherwise.
    """
    if len(route_1) > 2:  # Ensure route_1 has at least one customer to move (excluding depot)
        customer_idx = random.randint(1, len(route_1) - 2)  # Exclude depot (first and last)
        customer = route_1.pop(customer_idx)

        # Attempt to insert the customer into a feasible position in route_2
        for i in range(1, len(route_2)):
            temp_route = route_2[:i] + [customer] + route_2[i:]
            if is_feasible_multi([temp_route] + new_routes[:route_1_idx] + new_routes[route_1_idx + 1:], dist_matrix, time_windows, service_times):
                route_2.insert(i, customer)
                return True

        # If no feasible position was found, return the customer to its original route
        route_1.insert(customer_idx, customer)
    return False

# Function to remove an element by value and store its original position
def remove_element_by_value(lst, value):
    if value in lst:  # Check if the value exists in the list
        index = lst.index(value)  # Find the index of the value
        element = lst.pop(index)  # Remove the element
        return element, index
    else:
        return None, None  # If the value is not in the list

# Function to add the element back at its original position
def add_element_back(lst, element, index):
    if element is not None:  # Ensure the element exists
        lst.insert(index, element)
        
### this iterates through customers randomly
def create_new_route(new_routes, dist_matrix, time_windows, service_times):
    depot = 0
    shuffled_routes = random.sample(new_routes, len(new_routes))
    for route in shuffled_routes:
        # however - we CANNOT shuffle the order of customers, so we must randomly select one.
        shuffled_customers = random.sample(route[1:-1], len(route[1:-1]))
        for customer in shuffled_customers:
            temp_route = [depot, customer, depot]
            # we don't ever visit customers twice, so we can safely remove them by finding their index.
            removed_element, position = remove_element_by_value(route, customer)
            # route.remove(customer) # <---- check if this modifies "new_routes" so we remove customer from original route
            #print('the new routes are ', new_routes + [temp_route])
            if is_feasible_multi(new_routes + [temp_route], dist_matrix, time_windows, service_times):
                new_routes.append(temp_route)
                #print('new route was created: ', temp_route)
                return True
            else:
                add_element_back(route, removed_element, position)
    return False

def generate_feasible_neighbor_multi(routes, dist_matrix, time_windows, service_times):
    """
    Generates a feasible neighbor solution for the multi-route VRPTW problem by modifying the input routes.

    Parameters:
        routes (list of lists): The current solution represented as a list of routes, each route being a list of customer indices.
        dist_matrix (list of lists): The distance matrix where dist_matrix[i][j] is the distance from location i to location j.
        time_windows (list of tuples): Time windows for each location [(start, end), ...].
        service_times (list): Service times for each location.

    Returns:
        list of lists: A feasible neighbor solution.
    """
    # Copy the current routes to create a new neighbor solution
    new_routes = [route[:] for route in routes]

    # Select two random routes
    if len(new_routes) > 1:
        route_1_idx, route_2_idx = random.sample(range(len(new_routes)), 2)
        route_1 = new_routes[route_1_idx]
        route_2 = new_routes[route_2_idx]
    else:
        route_1_idx = route_2_idx = 0
        route_1 = new_routes[0]
        route_2 = new_routes[0]

    # Move a customer between routes
    if not move_customer(route_1, route_2, dist_matrix, time_windows, service_times, new_routes, route_1_idx):
        # If no move was possible, attempt to create a new route
        #unassigned_customers = set()
        #for route in new_routes:
        #    for customer in route[1:-1]:
        #        unassigned_customers.add(customer)
        create_new_route(new_routes, dist_matrix, time_windows, service_times)

    # Remove empty routes
    new_routes = [route for route in new_routes if len(route) > 2]

    # Ensure the modified routes are still feasible
    if not is_feasible_multi(new_routes, dist_matrix, time_windows, service_times):
        return routes  # Return the original routes if the neighbor is infeasible

    return new_routes

#def generate_feasible_neighbor_multi(solution, dist_matrix, time_windows, service_times):
#    """
#    Generate a feasible neighbor for a multi-vehicle solution by swapping or reassigning customers.
#    """
#    new_solution = [route.copy() for route in solution]
#    
#    for _ in range(10000):  # Try up to 100 times to generate a feasible neighbor
#        # Randomly choose an operation: move a customer or swap customers between routes
#        if len(new_solution)==1 or random.random() < 0.5:
#            # Move a customer between routes
#            source_route = random.choice(new_solution)
#            target_route = random.choice(new_solution)
#            if len(source_route) > 2:  # Ensure the source route has at least one customer to move
#                customer = source_route.pop(random.randint(1, len(source_route) - 2))
#                target_route.insert(random.randint(1, len(target_route) - 1), customer)
#                # remove source route if no customers
#                source_route = eliminate_nonsensical_routes(source_route)
#        else:  # Swap two customers within or between routes
#            # By default random.sample samples without replacement, so route1 and route2 will never be the same route.
#            route1, route2 = random.sample(new_solution, 2)
#            if len(route1) > 1 and len(route2) > 1:
#                try:
#                    idx1 = random.randint(1, len(route1) - 2)
#                    idx2 = random.randint(1, len(route2) - 2)
#                    route1[idx1], route2[idx2] = route2[idx2], route1[idx1]
#                except:
#                    import pdb
#                    pdb.set_trace()
#        
#        if is_feasible_multi(new_solution, dist_matrix, time_windows, service_times):
#            return new_solution
#    return None

# Simulated Annealing Algorithm
def simulated_annealing_multi(dist_matrix, time_windows, service_times):
    print('solving using simulated_annealing_multi')
    current_solution = generate_initial_solution(dist_matrix, time_windows, service_times)
    current_cost = calculate_cost_multi(current_solution, dist_matrix)
    best_solution = current_solution
    best_cost = current_cost

    temperature = initial_temperature
    k = 0
    while temperature > stopping_temperature:
        k+=1
        if k%1000==0:
            print('iteration k=', k, ' and the temperature is ', temperature)
        
        new_solution = generate_feasible_neighbor_multi(current_solution, dist_matrix, time_windows, service_times)
        if new_solution is None:
            continue  # Skip infeasible solutions
        #else:
        #    print('new, feasible solution was explored ', new_solution)
        new_cost = calculate_cost_multi(new_solution, dist_matrix)

        # Acceptance probability
        if new_cost < current_cost:
            current_solution, current_cost = new_solution, new_cost
            if new_cost < best_cost:
                best_solution, best_cost = new_solution, new_cost
        else:
            # Accept worse solutions with a certain probability
            acceptance_probability = math.exp((current_cost - new_cost) / temperature)
            if random.random() < acceptance_probability:
                current_solution, current_cost = new_solution, new_cost

        # Cool down
        temperature = temperature * cooling_rate
    print('number of iterations was k=', k)
    return best_solution, best_cost

