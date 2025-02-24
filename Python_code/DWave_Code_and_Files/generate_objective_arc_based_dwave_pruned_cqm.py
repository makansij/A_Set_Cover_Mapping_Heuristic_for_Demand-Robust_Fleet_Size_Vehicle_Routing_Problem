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
from generate_constraints_arc_based_dwave_pruned_cqm import is_fixed

def generate_objective(cqm_model):
  sum_list = []
  for j in range(1, cqm_model.num_customers + 1):
      for t_ix in range(cqm_model.num_time_values):
          if is_fixed(cqm_model, 0, 0, j, t_ix):
              continue
          else:
              var_string='x_'+str(0)+'_'+str(0)+'_'+str(j)+'_'+str(t_ix)
              exec_string='sum_list.append(cqm_model.'+var_string+')'
              exec(exec_string)
  cqm_model.set_objective(sum(sum_list))
  return cqm_model

