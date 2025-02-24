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

def generate_objective(m):
  sum_list = []
  for k in range(m.num_agents):
      for j in range(1, m.num_customers + 1):
          sum_list.append(m.x[k,0,j])

  objective_expression = pe.quicksum(sum_list)
  m.del_component('objective_fn_expression')
  m.add_component('objective_fn_expression', pe.Objective(expr = objective_expression, sense = pe.minimize))
  return m
