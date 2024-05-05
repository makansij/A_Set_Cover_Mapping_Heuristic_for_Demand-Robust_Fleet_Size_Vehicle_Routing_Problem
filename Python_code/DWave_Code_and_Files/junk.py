def generate_constraints(model):
    model.del_component('constraint_1')
    model.add_component('constraint_1', pe.Constraint(expr=(4*model.w1 + model.w2 <= 28)))

    model.del_component('constraint_2')
    model.add_component('constraint_2', pe.Constraint(expr=(model.y1 + 4*model.y2 <= 27)))
    
    model.del_component('constraint_3')
    model.add_component('constraint_3', pe.Constraint(expr=(model.z1 - model.z2 <= 1)))

    model.del_component('c_1')
    model.add_component('c_1', pe.Constraint(expr=(model.w1 <= 28)))
    model.del_component('c_2')
    model.add_component('c_2', pe.Constraint(expr=(model.w2 <= 28)))

    model.del_component('c_3')
    model.add_component('c_3', pe.Constraint(expr=(model.x1 <= 28)))
    model.del_component('c_4')
    model.add_component('c_4', pe.Constraint(expr=(model.x2 <= 28)))

    model.del_component('c_5')
    model.add_component('c_5', pe.Constraint(expr=(model.y1 <= 28)))
    model.del_component('c_6')
    model.add_component('c_6', pe.Constraint(expr=(model.y2 <= 28)))

    model.del_component('c_7')
    model.add_component('c_7', pe.Constraint(expr=(model.z1 <= 28)))
    model.del_component('c_8')
    model.add_component('c_8', pe.Constraint(expr=(model.z2 <= 28)))


    return model
