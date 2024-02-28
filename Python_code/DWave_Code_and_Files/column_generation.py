
import pyomo.environ as pe
import generate_constraints_base_master_problem as gen_constr
import generate_objective_base_master_problem as gen_obj
import generate_constraints_weighted_set_cover as gen_constr_wsc
import generate_objective_weighted_set_cover as gen_obj_wsc

def solve_cgsp(time_table, distance_matrix):
    # time_table and distance_matrix are for scenario k
    # new plan we only use agents of type 0
    new_plan = {0: [[0,1, 4], [0, 2, 4], [0, 3, 4]], 1: []}
    return new_plan

def setup_base_master_problem(timetables, distance_matrices, num_scenarios, T, P):
    mp = pe.ConcreteModel() 
    mp.num_scenarios = num_scenarios = 2
    mp.num_types = T = 2
    mp.num_agents = P = 5
    mp.timetables = timetables
    mp.distance_matrices = distance_matrices
    
    mp.c_0 = [1]*T
    mp.sigma = [2]*num_scenarios
    # we are solving the relaxation, so this is in the reals
    mp.w_max = pe.Var(domain=pe.NonNegativeReals)
    mp.y = pe.Var(range(mp.num_scenarios), range(mp.num_types), domain=pe.NonNegativeReals)
    mp.x = pe.Var(range(mp.num_types), domain=pe.NonNegativeReals)

    # this dictionary tells us the current number of plans for each scenario
    mp.num_plans=dict(zip(range(mp.num_scenarios),[0]*mp.num_scenarios))
    mp.z = pe.Var(pe.NonNegativeIntegers, pe.NonNegativeIntegers, dense=False)

    mp = gen_constr.get_initial_plans(mp)
    mp.dual = pe.Suffix(direction=pe.Suffix.IMPORT)

    return mp


def create_base_master_problem(timetables, distance_matrices, T, P):
    num_scenarios = len(timetables)

    ## base master problem
    mp = setup_base_master_problem(timetables, distance_matrices, num_scenarios, T, P)
    mp = gen_constr.generate_constraints(mp)
    mp = gen_obj.generate_objective(mp)

    #cgsp_list = []
    #for k in range(num_scenarios):
    #    cgsp = setup_column_generation_subproblem(timetables, distance_matrices, T, P)
    #    cgsp_list.append(cgsp)

    #initial_plans = mp.A

    return mp #, cgsp_list, initial_plans

def solve_cgsp_scenario_k(mp, k):
    #TODO:  We need to think about how to utilize previous routes or ensure we always create new ones
    routes = generate_routes(mp, k)
    new_plan = solve_weighted_set_cover(routes, mp)
    return routes, new_plan

def generate_routes(mp, k):
    # the way we've been generating routes in the past is by generating routes such that we have enough routes such that 
    # ...each type covers all customers.
    # these are in the form of agent_types_routes_dict
    all_types = range(mp.num_types)
    time_table = mp.timetables[k]
    distance_matrix = mp.distance_matrices[k]
    agent_types_routes_service_times_dict = gen_routes.generate_routes_for_all_agent_types(all_types, time_table, distance_matrix, compatibility_heuristic=False, phi=None, rho=None)
    agent_types_routes_dict = gen_routes.extract_routes_only(agent_types_routes_service_times_dict)
    # agent_types_routes_dict = {0: [[0,1,2,3,4]], 1: [[0, 1, 4], [0, 3, 4], [0, 2, 4]]}
    return agent_types_routes_dict

def get_new_plan(m):
    plan_dict = {}
    for s in range(m.num_sets):
        if m.x[s].value==1.0:
            type_route_tuple = m.types_routes_tuples[s]
            type_ix = type_route_tuple[0]
            route = m.S_sets[s]
            if type_ix in plan_dict:
                plan_dict[type_ix].append(route)
            else:
                plan_dict[type_ix] = [route] 
    for type_ix in range(m.num_types):
        if type_ix not in plan_dict.keys():
            plan_dict[type_ix] = []        
    # sanity check: len(plan_dict) should == num_types
    assert(len(plan_dict)==m.num_types)
    return plan_dict

def solve_weighted_set_cover(routes, mp):
    m = utils.setup_weighted_set_cover(routes, mp)
    m = gen_constr_wsc.generate_constraints(m)
    m = gen_obj_wsc.generate_objective_weighted_set_cover(m)

    solver = pe.SolverFactory('gurobi')
    results = solver.solve(m)
    plan_dict = get_new_plan(m)
    return plan_dict

def solve_demand_robust_fleet_size(timetables, distance_matrices, T, P, solver, iterations=30):
    print('solving DRFSP')
    mp, cgsp_list, plans = create_base_master_problem(timetables, distance_matrices, T, P)

    if '_persistent' not in solver:
        raise RuntimeError(
            'solver must be a string for pe.SolverFactory and persistent'
        )

    mp_s = pyo.SolverFactory(solver)
    cgsp_s = pyo.SolverFactory(solver)

    mp_s.set_instance(mp)
    cgsp_s.set_instance(cgsp)

    break_flag=True
    for _ in range(iterations):
        mp_s.solve()

        red_costs=[]
        for k in range(mp.num_scenarios):
            new_plan = solve_cgsp_scenario_k(mp, k)
            red_cost = get_red_cost(new_plan, mp, k)
            red_costs.append(red_cost)

        for rc in red_costs:
            if rc < 0:
                break_flag = False
                mp = add_plan_and_variable(mp)

        if break_flag:
            break    

        # else we'll add the column from cgsp
        new_pattern_var = cgsp.pattern.add()
        np_widths = []
        np_constraints = []
        pattern = dict()

        for width, var in ks.widths.items():
            cut_number = int(round(pe.value(var)))
            if cut_number == 0:
                continue
            np_widths.append(cut_number)
            np_constraints.append(cs.demand[width])

            pattern[width] = cut_number

        patterns[len(cs.pattern)] = pattern

        cs_s.add_column(cs, new_pattern_var, 1.0, np_constraints, np_widths)

    # heuristically solve the cutting stock problem with integer restrictions
    # to get an integer feasible solution

    cs.pattern.domain = pe.NonNegativeIntegers
    for var in cs.pattern.values():
        cs_s.update_var(var)
    del cs.dual

    cs_s.solve()

    return cs, patterns


if __name__ == '__main__':
    import sys

    solver = sys.argv[1]

    cs, patterns = solve_cutting_stock(demand, W, solver)

    print('Sheets Required: ' + str(int(pe.value(cs.obj))))
    print('Repetition\tPattern')
    for idx, var in cs.pattern.items():
        quantity = int(pe.value(var))
        if quantity > 0:
            print_str = str(quantity) + '\t\t'
            for width, number in patterns[idx].items():
                print_str += str(int(number)) + ':' + str(int(width)) + ', '
            print(print_str[:-2])
