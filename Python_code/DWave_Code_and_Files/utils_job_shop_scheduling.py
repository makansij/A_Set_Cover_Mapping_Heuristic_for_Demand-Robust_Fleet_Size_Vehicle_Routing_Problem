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
  model.add_component('ts', pe.Var(range(num_jobs), initialize=ts_init, within=pe.Reals))
  
  # x
  def x_init(model,  i, m):
      x = np.zeros((num_jobs, num_machines))
      return x[i,m]
  
  model.del_component('x')
  model.del_component('x_index')
  for i in range(num_machines):
      comp_name = 'x_index_'+str(i)
      model.del_component(comp_name)
  model.add_component('x', pe.Var(range(num_jobs), range(num_machines), initialize=x_init, within=pe.Reals))
  
  # y
  def y_init(model, i, j):
      y = np.zeros((num_jobs, num_machines))
      return y[i,j]
  
  model.del_component('y')
  model.del_component('y_index')
  for i in range(num_machines):
      comp_name = 'y_index_'+str(i)
      model.del_component(comp_name)
  model.add_component('y', pe.Var(range(num_jobs), range(num_machines), initialize=y_init, within=pe.Reals))
  
  # # Create Objective function
  def f(model):
      obj=0
      for i in range(num_jobs):
          for k in range(num_machines):
              obj = obj + model.C[i,k]*model.x[i,k]
      return obj
  
  model.del_component('f')
  model.add_component('f', pe.Objective(rule=f, sense=pe.minimize))

  # for now set to 1000, later fix
  model.U = 1000

  return model
   
