#  ___________________________________________________________________________
#
#  Pyomo: Python Optimization Modeling Objects
#  Copyright (c) 2008-2022
#  National Technology and Engineering Solutions of Sandia, LLC
#  Under the terms of Contract DE-NA0003525 with National Technology and
#  Engineering Solutions of Sandia, LLC, the U.S. Government retains certain
#  rights in this software.
#  This software is distributed under the 3-clause BSD License.
#  ___________________________________________________________________________


import pyomo.environ as pe


def setup_base_master_problem(num_scenarios, T, P):
    mp = pe.ConcreteModel()
    mp.num_scenarios = num_scenarios
    mp.num_types = T
    mp.num_agents = P

    mp.c_0 = [1]*T
    mp.sigma = [2]*num_scenarios
    # we are solving the relaxation, so this is in the reals
    mp.w_max = pe.Var(domain=pe.NonNegativeReals)
    mp.y = pe.Var(range(mp.num_scenarios), range(mp.num_types), domain=pe.NonNegativeReals)
    mp.x = pe.Var(range(mp.num_types), domain=pe.NonNegativeReals)

    # add the mp.z_k_q variables
    for k in range(mp.num_scenarios):
        exec_string='mp.z_'+str(k)+' = pe.VarList(domain=pe.NonNegativeReals)'
        exec(exec_string)

    #mp.A = get_initial_plans(mp)

    # generate initial Plans
    #for k in range(num_scenarios):
    #    initial_sets_keys = [key for key in mp.initial_sets_b.keys() if key[0] == k]
    #    for i, key_b  in enumerate(initial_sets_keys):
    #        b = key_b[1]
    #        # keep track of which index corresponds to k,a,b in dictionary "indices_dict"
    #        mp.indices_dict[(k,a,b)] = index
    #        mp.z.add()
    #        index = index + 1

    # For each scenario, generate the constraint to choose only one plan
    for k in range(num_scenarios):
        expression_k = sum([mp.z_k[i] for i in range(len(mp.z_k))]) == 1
        label = 'agent_supply_'+str(k)
        mp.del_component(label)
        mp.add_component(label, pe.Constraint(expression_k))

    mp = generate_constraints(mp)

    return mp

def setup_column_generation_subproblem(initial_sets_a, initial_sets_b, num_scenarios, T, P):
    cgsp = pe.ConcreteModel()
    cgsp.num_scenarios = num_scenarios
    cgsp.num_types = T
    cgsp.num_agents = P

    cgsp.c_0 = [1]*T
    cgsp.initial_sets_a = initial_sets_a
    cgsp.initial_sets_b = initial_sets_b
    cgsp.A = len(initial_sets_a)
    cgsp.B = len(initial_sets_b)
    cgsp.sigma = [2]*num_scenarios

    # create a binary variable for each xi_tp_a
    cgsp.xi_a = pe.Var(range(cgsp.num_types), range(cgsp.num_agents), range(cgsp.A), domain=pe.Binary)
    # create a binary variable for each xi_ktp_b
    cgsp.xi_kb = pe.Var(range(cgsp.num_scenarios), range(cgsp.num_types), range(cgsp.num_agents), range(cgsp.B), domain=pe.Binary)
    # set equal to zero the ones that don't exist in initial_sets_b
    index = 1

    for k in range(num_scenarios):
        for t in range(cgsp.num_types):
            for p in range(cgsp.num_agents):
                initial_sets_keys = [key for key in cgsp.initial_sets_b.keys() if key[0] == k]
                for i, key_b  in enumerate(initial_sets_keys):
                    b = key_b[1]
                    cgsp.indices_dict[(k,a,b)] = index

    return mp

def generate_constraints(mp):
    # add constraints
    mp = generate_constraint_one_per_scenario(mp)
    mp = generate_constraint_same_initial_set(mp)
    mp = generate_constraint_min_max(mp)
    return mp

def generate_constraint_one_per_scenario(mp):
    def one_per_scenario_rule(m, k):
        sum_list = []
        for a in range(m.A):
            initial_sets_keys = [key for key in mp.initial_sets_b.keys() if key[0] == k]
            for i, key_b  in enumerate(initial_sets_keys):
                b = key_b[1]
                index = m.indices_dict[(k,a,b)]
                sum_list.append(m.z[index])
        return pe.quicksum(sum_list) == 1

    # add the "one per scenario" constraint
    mp.del_component('one_per_scenario')
    mp.del_component('one_per_scenario_index')
    mp.add_component('one_per_scenario', pe.Constraint(range(mp.num_scenarios), rule=one_per_scenario_rule))

    return mp

def generate_constraint_same_initial_set(mp):
     def same_initial_set_rule(m, k, t, p):
         sum_list = []
         for a in range(m.A):
             initial_sets_keys = [key for key in m.initial_sets_b.keys() if key[0] == k]
             for i, key_b  in enumerate(initial_sets_keys):
                 b = key_b[1]
                 index = m.indices_dict[(k,a,b)]
                 val = m.initial_sets_a[a][(t, p)]
                 sum_list.append(val*m.z[index])
         return m.y[t,p] - pe.quicksum(sum_list) == 0

     # add the "one per scenario" constraint
     mp.del_component('same_initial_set')
     mp.del_component('same_initial_set_index')
     mp.add_component('same_initial_set', pe.Constraint(range(mp.num_scenarios), range(mp.num_types), range(mp.num_agents), rule=same_initial_set_rule))
     return mp
    
def generate_constraint_min_max(mp):
    def min_max_rule(m, k):
        sum_list = []
        for t in range(m.num_types):
            for p in range(m.num_agents):
                for a in range(m.A):
                    # extract only entries for current scenario k
                    initial_sets_keys = [key for key in m.initial_sets_b.keys() if key[0] == k]
                    for i, key_b  in enumerate(initial_sets_keys):
                        b = key_b[1]
                        index = m.indices_dict[(k,a,b)]
                        val = m.initial_sets_b[key_b][(t, p)]
                        sum_list.append(m.c_0[t]*val*m.z[index])
        return m.z_max - m.sigma[k]*pe.quicksum(sum_list) == 1

    # add the "one per scenario" constraint
    mp.del_component('min_max')
    mp.del_component('min_max_index')
    mp.add_component('min_max', pe.Constraint(range(mp.num_scenarios), rule=min_max_rule))

    return mp


def get_initial_sets(timetables, distance_matrices, T, P):
#     initial_sets_a = {
#                     a_1:
#                         {(type_A, agent_ix): 1},
#                         {(type_B, agent_ix): 1}
#                     }
#    initial_sets_b = {
#                    (k, b_1):
#                         {('A',0): 1}
#                    }

    initial_sets_a = {
                    0:
                        {(0,0): 0},
                    1:
                        {(0,0): 1}
                    }
    
    initial_sets_b = {
                    (0,0):
                         {(0,0): 0},
                    (1,0):
                         {(0,0): 1}
                    }
    return initial_sets_a, initial_sets_b

def create_base_master_problem(timetables, distance_matrices, T, P):
    num_scenarios = len(timetables)

    # generate initial feasible routes
    initial_sets_a, initial_sets_b = get_initial_sets(timetables, distance_matrices, T, P)
    
    ## base master problem
    mp = setup_base_master_problem(initial_sets_a, initial_sets_b, num_scenarios, T, P)

    cgsp_list = []
    for k in range(num_scenarios):
        cgsp = setup_column_generation_subproblem(initial_sets_a, initial_sets_b, num_scenarios, T, P)
        cgsp_list.append(cgsp)

#     cs.obj = pe.Objective(expr=pe.quicksum(cs.pattern.values()), sense=pe.minimize)
#     cs.dual = pe.Suffix(direction=pe.Suffix.IMPORT)
    
#     ## knapsack cut generator - CGSP
#     ks = pe.ConcreteModel()

#     ks.widths = pe.Var(demand.keys(), within=pe.NonNegativeIntegers)

#     ks.knapsack = pe.Constraint(
#         expr=pe.quicksum(width * ks.widths[width] for width in demand) <= W
#     )

#     # blank objective, set by the dual values of cs
#     ks.obj = pe.Objective(expr=0, sense=pe.maximize)

    return mp

def solve_cutting_stock(demand, W, solver, iterations=30):
    print('solving toy example')
    cs, ks, patterns = create_base_cutting_stock(demand, W)

    if '_persistent' not in solver:
        raise RuntimeError(
            'solver must be a string for pe.SolverFactory and persistent'
        )

    cs_s = pe.SolverFactory(solver)
    ks_s = pe.SolverFactory(solver)

    cs_s.set_instance(cs)
    ks_s.set_instance(ks)

    for _ in range(iterations):
        cs_s.solve()

        duals = {width: cs.dual[cs.demand[width]] for width in demand}

        ks.obj.expr = sum(duals[width] * ks.widths[width] for width in demand)

        ks_s.set_objective(ks.obj)

        ks_s.solve()
        import pdb
        pdb.set_trace()

        if pe.value(ks.obj) <= 1:
            # no better column
            break

        # else we'll add the column from ks
        new_pattern_var = cs.pattern.add()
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
