import pyomo.environ as pe

def generate_objective(m):
    m.del_component('objective_fn_expression')
    m.add_component('objective_fn_expression', pe.Objective(expr = sum(m.c_0[t]*m.x[t] for t in range(m.num_types)) + m.w_max, sense=pe.minimize))
    return m


