#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
import itertools
from itertools import chain, combinations

def generate_constraints(model):
    model = generate_constraint_release_time(model)
    model = generate_constraint_due_time(model)
    model = generate_constraint_assignment(model)
    model = generate_constraint_assignment_and_sequencing(model)
    model = generate_constraint_times_consistent(model)
    model = generate_constraint_job_sequence(model)
    model = generate_constraint_different_machines(model)
    return model

def release_time_rule(model, i):
    return model.ts[i] >= model.R[i]

def generate_constraint_release_time(model):
    model.constraint_release_time = pe.Constraint(range(model.num_jobs), rule = release_time_rule)
    return model

def due_time_rule(model, i):
    return model.ts[i] >= model.D[i]

def generate_constraint_due_time(model):
    model.constraint_due_time = pe.Constraint(range(model.num_jobs), rule = due_time_rule)
    return model

def assignment_rule(model, i):
    sum_list = []
    for m in range(model.num_machines):
        sum_list.append(model.x[i, m]) 
    return pe.quicksum(sum_list) == 1

def generate_constraint_assignment(model):
    model.constraint_assignment = pe.Constraint(range(model.num_jobs), rule = assignment_rule)
    return model

def assignment_and_sequencing_rule(model, i, m):
    j = i+1
    return model.y[i,j] + model.y[j,i] >= model.x[i,m] + model.x[j,m] - 1

def generate_constraint_assignment_and_sequencing(model):
    model.constraint_assignment_and_sequencing = pe.Constraint(range(model.num_jobs-1), range(model.num_machines), rule = assignment_and_sequencing_rule)
    return model


