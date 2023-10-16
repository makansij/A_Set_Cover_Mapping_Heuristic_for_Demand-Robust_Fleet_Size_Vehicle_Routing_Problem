#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np


def generate_objective(m):
  m.del_component('objective_fn_expression')
  m.add_component('objective_fn_expression', pe.Objective(expr = m.z, sense = pe.minimize))
  return m

