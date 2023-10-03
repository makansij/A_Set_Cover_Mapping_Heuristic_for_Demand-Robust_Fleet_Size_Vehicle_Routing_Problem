#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np


def generate_objective(m):
  sum_list = []
  T = pe.value(m.T)
  P = pe.value(m.P)
  for t in range(T):
    for p in range(P):
      for j in range(m.num_nodes + 1):
        if j==0:
          continue
        else:
          sum_list.append(m.c_matrix[t].value*m.x[t, p, 0, j])
  objective_fn_expression = pe.quicksum(sum_list)
  m.del_component('objective_fn_expression')
  m.add_component('objective_fn_expression', pe.Objective(expr = objective_fn_expression, sense = pe.minimize))
  return m

