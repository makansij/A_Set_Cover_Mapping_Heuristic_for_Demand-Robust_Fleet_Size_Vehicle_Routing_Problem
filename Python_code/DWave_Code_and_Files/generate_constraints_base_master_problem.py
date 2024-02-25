import pyomo.environ as pe


def get_initial_plans(mp):
    A = {}
    scenario_plan_dict={}
    
    # k=0
    plan_1 = {0: [[0, 1, 4, 5], [0, 3, 5]], 1: [[0, 2, 5]]}
    plan_2 = {0: [[0, 1,5]], 1: [[0, 3, 5], [0, 2, 4, 5]]}
    A[0] ={1: plan_1, 2: plan_2}
    
    # k=1
    plan_1 = {0: [[0, 4, 5], [0, 3, 5]], 1: [[0, 1, 2, 5]]}
    plan_2 = {0: [[0, 1,5], [0, 4, 3, 5]], 1: [[0, 2, 5]]}
    A[1] ={1: plan_1, 2: plan_2}
    mp.A = A
    return mp

def generate_constraints(num_scenarios, T, P):
    mp = generate_constraint_choose_one(mp)
    mp = generate_constraint_agent_supply(mp)
    mp = generate_constraint_min_max(mp)
    return mp

def generate_constraint_choose_one(mp):
    # For each scenario, generate the constraint to choose only one plan
    for k in range(mp.num_scenarios):
        mp.del_component('one_per_scenario_'+str(k))
        eval_string = 'sum([mp.z_'+str(k)+'[i] for i in range(1, len(mp.z_'+str(k)+')+1)]) == 1'
        print(eval_string)
        expression_k= eval(eval_string)
        mp.add_component('one_per_scenario_'+str(k), pe.Constraint(expr=expression_k))
    return mp


def agent_supply_rule(m, k, t):
    LHS = m.x[t] + m.y[k,t]
    sum_list=[]
    # must start at 1 because m.z_<k> starts at 1
    for q in range(1,len(m.A[k])+1):
        num_agents_type_t = len(m.A[k][q][t])
        # exec_string= 'new_term = num_agents_type_t * m.z_'+str(k)+'[q]'
        # print(exec_string)
        # exec(exec_string)
        # print(new_term)
        eval('sum_list.append(num_agents_type_t * m.z_'+str(k)+'[q])')
    return LHS >= pe.quicksum(sum_list)
            
def generate_constraint_agent_supply(m):
    mp.del_component('coverage_constraint_agent_supply')
    mp.del_component('coverage_constraint_agent_supply_index')
    for x in range(mp.num_scenarios):
        mp.del_component('coverage_constraint_agent_supply_index_'+str(x))
    mp.add_component('coverage_constraint_agent_supply', pe.Constraint(range(mp.num_scenarios), range(mp.num_types), rule = agent_supply_rule))
    return mp

def min_max_rule(m, k): 
    sum_list = []
    for t in range(m.num_types):
      sum_list.append(m.c_0[t]*(m.y[k, t]))
    return m.sigma[k]*pe.quicksum(sum_list) <= m.w_max
  
def generate_constraint_min_max(m):
    m.del_component('min_max')
    m.del_component('min_max_index') 
    m.add_component('min_max', pe.Constraint(range(m.num_scenarios), rule = min_max_rule))
    return m 

