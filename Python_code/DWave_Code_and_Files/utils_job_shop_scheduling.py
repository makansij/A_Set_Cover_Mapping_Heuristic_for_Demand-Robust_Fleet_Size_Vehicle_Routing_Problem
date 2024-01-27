#!/usr/bin/env python
# coding: utf-8


import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np

def setup_job_shop_model(num_jobs, num_machines):
  # Create Pyomo model (only works with ConcreteModel)
  model = pe.ConcreteModel()
  num_jobs=2
  model.num_jobs = num_jobs
  num_machines=2
  model.num_machines = num_machines

  # release date
  def R_init(model, i):
      R=np.array([[0,0]])
      return R[0,i]
  
  model.del_component('R')
  model.add_component('R', pe.Param(range(num_jobs), mutable=True, initialize=R_init))
  
  # due date
  def D_init(model, i):
      D=np.array([[3,3]])
      return D[0,i]
  
  model.del_component('D')
  model.add_component('D', pe.Param(range(num_jobs), mutable=True, initialize=D_init))
  
  # processing time
  def P_init(model, i,m):
      P = np.array([[1, 0.5],
                     [2, 0.5]])
      return P[i,m]
  
  model.del_component('P')
  model.add_component('P', pe.Param(range(num_jobs), range(num_machines), mutable=True, initialize=P_init))
  
  # costs
  def C_init(model, i, m):
      C = np.array([[0.5, 1.0],
                     [1.0, 2.0]])
      return C[i,m]
  
  model.del_component('C')
  model.del_component('C_index')
  model.add_component('C', pe.Param(range(num_jobs), range(num_machines), mutable=True, initialize=C_init))
 
  # variables
  # ts
  def ts_init(model, i):
      ts = np.array([[1,1]])
      return ts[0,i]
  
  model.del_component('ts')
  model.del_component('ts_index')
  model.add_component('ts', pe.Var(range(num_jobs), initialize=ts_init, within=pe.NonNegativeReals))
  
  # x
  def x_init(model,  i, m):
      x = np.zeros((num_jobs, num_machines))
      return x[i,m]
  
  model.del_component('x')
  model.del_component('x_index')
  for i in range(model.num_machines):
      comp_name = 'x_index_'+str(i)
      model.del_component(comp_name)
  model.add_component('x', pe.Var(range(model.num_jobs), range(model.num_machines), initialize=x_init, within=pe.Reals))
  
  # y
  def y_init(model, i, j):
      y = np.zeros((model.num_jobs, model.num_machines))
      return y[i,j]
  
  model.del_component('y')
  model.del_component('y_index')
  for i in range(model.num_jobs):
      comp_name = 'y_index_'+str(i)
      model.del_component(comp_name)
  model.add_component('y', pe.Var(range(model.num_jobs), range(model.num_machines), initialize=y_init, within=pe.Reals))
  
  # for now set to 1000, later fix
  model.U = 1000
  return model

def get_relaxed_MILP(model):
  # remove variable y and its indices   
  model.del_component('y')
  model.del_component('y_index')
  for i in range(model.num_jobs):
      comp_name = 'y_index_'+str(i)
      model.del_component(comp_name)

  constraint_list = ['constraint_assignment_and_sequencing', 'constraint_times_consistent', 'constraint_job_sequence', 'constraint_different_machines']
  for constr in constraint_list:
    ix_list = eval('list(model.'+constr+'_index)')
    model.del_component(constr+'_index')
    for elm in ix_list:
        str_list = [str(ix) for ix in elm]
        new_str = '_'.join(str_list)
        model.del_component(constr+'_index_'+new_str)
  return model

def solve_job_shop_scheduling(model):
  solver = pyomo.opt.SolverFactory('gurobi')
  results = solver.solve(model)
  return results, model
 
