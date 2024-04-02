def process_block(ix_based_path, block, N):
    var_value_tuples_block = []
    for ix, (i,s) in enumerate(ix_based_path):
        curr_i = i
        curr_s = s
        # cqm_model = remove_constr_cover_customers_in_path(cqm_model, i)          
        for var in block:            
            ### remove constraints first because they cascade
            # remove_flow_constraints(curr_i, curr_s, ix, var, ix_based_path, cqm_model, concatenate_at_start, concatenate_at_end, new_path)
            if check_outgoing(curr_i, curr_s, ix, var, ix_based_path, N):
                var_value_tuples_block.append((var,0))
            if check_incoming(curr_i, curr_s, ix, var, ix_based_path, N):
                var_value_tuples_block.append((var,0))
            if check_path_variable(var, ix, ix_based_path):
                # path variables are the only ones we fix to 1
                var_value_tuples_block.append((var,1))
    return var_value_tuples_block

def check_path_variable(var, ix, ix_based_path):
    if ix==len(ix_based_path)-1:
        return False
    else:
        i_s='_'.join(ix_based_path[ix])
        j_t='_'.join(ix_based_path[ix+1])
        var_string = 'x_'+i_s+'_'+j_t
        if var_string==var:
            return True

def check_outgoing(curr_i, curr_s, ix, var, ix_based_path, N):
    # no such thing as variables outgoing from the final depot, so return False
    if curr_i == str(N):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_outgoing(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N)
    if invalid_flow:
        return True
    return False

def get_interior_flag(ix, ix_based_path):
    if ix in [0,len(ix_based_path)-1]:                                                                               
        return False
    else:
        return True

def check_invalid_flow_outgoing(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N):
    i=var.split('_')[1]
    s=var.split('_')[2]
    j=var.split('_')[3]
    t=var.split('_')[4]
    if interior_flag:
        if all([i==curr_i, s!=curr_s]):
            # return True -> invalid flow by condition (1)
            return True
        next_i = ix_based_path[ix+1][0]
        next_s = ix_based_path[ix+1][1]
        if all([i==curr_i, s==curr_s]) and any([j!=next_i, t!=next_s]):
            # return True -> invalid flow by condition (2) 
            return True
    else:
        # print('exterior')
        # if ix is exterior, and curr_i is depot, then only need to check that if j,t is not equal to next element in ix_based_path
        if curr_i==str(N):
            print('something is wrong - it should never get here')
            return False
        if curr_i==str(0) and curr_s==str(0):
            next_i = ix_based_path[ix+1][0]
            next_s = ix_based_path[ix+1][1]
            if all([j==next_i, t!=next_s]):
                return True #-> invalid flow
        else: 
            if ix==0:
                if all([i==curr_i, s!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                next_i = ix_based_path[ix+1][0]
                next_s = ix_based_path[ix+1][1]
                if all([i==curr_i, s==curr_s]) and any([j!=next_i, t!=next_s]):
                    # return True -> invalid flow by condition (2) 
                    return True
            if ix==len(ix_based_path)-1:
                if all([i==curr_i, s!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                # return True -> invalid flow
    # if none of the conditions for pruning are met, then return False
    return False

def check_incoming(curr_i, curr_s, ix, var, ix_based_path, N):
    # no such thing as variables incoming into original depot, so return False
    if curr_i == str(0):
        return False
    interior_flag = get_interior_flag(ix, ix_based_path)
    invalid_flow = check_invalid_flow_incoming(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N)
    if invalid_flow:
        return True
    return False

def check_invalid_flow_incoming(curr_i, curr_s, ix, var, ix_based_path, interior_flag, N):
    i=var.split('_')[1]
    s=var.split('_')[2]
    j=var.split('_')[3]
    t=var.split('_')[4]
    if interior_flag:
        # print('interior')
        if all([j==curr_i, t!=curr_s]):
            # return True -> invalid flow by condition (1)
            return True
        prev_i = ix_based_path[ix-1][0]
        prev_s = ix_based_path[ix-1][1]
        if all([j==curr_i, t==curr_s]) and any([i!=prev_i, s!=prev_s]):
            # return True -> invalid flow by condition (2)
            return True
    else:
        # if ix is exterior, and curr_i is depot, then only need to check that if j,t is not equal to next element in ix_based_path
        if curr_i=='0':
            print('something is wrong - should never get here.  No incoming variables to original depot')
            return False
        if curr_i==str(N):
            return False
        else: 
            if ix==0:                
                if all([j==curr_i, t!=curr_s]):
                    # return True -> invalid flow
                    return True
            if ix==len(ix_based_path)-1:
                if all([j==curr_i, t!=curr_s]):
                    # return True -> invalid flow by condition (1)
                    return True
                prev_i = ix_based_path[ix-1][0]
                prev_s = ix_based_path[ix-1][1]
                if all([j==curr_i, t==curr_s]) and any([i!=prev_i, s!=prev_s]):
                    # return True -> invalid flow by condition (2)
                    return True
    # if none of the conditions for pruning are met, then return False
    return False
#dummy
