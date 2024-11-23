#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np
from itertools import chain, combinations
from dimod import BinaryQuadraticModel
from pyqubo import Array, Placeholder, Constraint
from generate_constraints_arc_based_dwave_pruned import is_fixed

def generate_objective(m):
  objective = 0
  for j in range(1, m.num_customers + 1):
      for t_ix in range(m.num_time_values):
          if is_fixed(m, 0, 0, j, t_ix):
              continue
          else:
              single_term = m.x[0 ,0, j, t_ix]
              single_constraint = Constraint(single_term, label="objective_j={}_t_ix={}".format(j, t_ix))
              objective += single_constraint
  return objective

