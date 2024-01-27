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
    return model.ts[0,i] >= model.R[0,i]

def generate_constraint_release_time(model):
    model.constraint_release_time = pe.Constraint(range(model.num_jobs), rule = release_time_rule)
    return model


