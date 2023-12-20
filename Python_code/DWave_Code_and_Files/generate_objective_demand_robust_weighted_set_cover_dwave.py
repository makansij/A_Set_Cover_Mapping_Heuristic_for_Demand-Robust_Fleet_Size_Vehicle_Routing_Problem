#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np


def generate_objective(cqm_model):
  # set objective
  cqm_model.set_objective(cqm_model.z)
  return cqm_model

