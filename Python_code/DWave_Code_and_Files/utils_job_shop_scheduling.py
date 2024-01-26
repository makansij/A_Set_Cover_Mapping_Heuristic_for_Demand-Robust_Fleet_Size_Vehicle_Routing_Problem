#!/usr/bin/env python
# coding: utf-8


import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')

import pyomo
import pyomo.environ as pe
import numpy as np

def setup_job_shop_model(num_jobs, num_machines):
  # Create Pyomo model (only works with ConcreteModel)
  m = pe.ConcreteModel()
  num_jobs=2
  m.num_jobs = num_jobs
  num_machines=2
  m.num_machines = num_machines

  # release date
  def R_init(i,m):
      R=np.array([[0,0]])
      return R[0,i]
  
  m.del_component('R')
  m.add_component('R', pe.Param(range(num_jobs), mutable=True, initialize=R_init))
  
  # due date
  def D_init(i,m):
      D=np.array([[3,3]])
      return D[0,i]
  
  m.del_component('D')
  m.add_component('D', pe.Param(range(num_jobs), mutable=True, initialize=D_init))
  
  # processing time
  def P_init(i,m):
      P = np.array([[1, 0.5],
                     [2, 0.5]])
      return P[i,m]
  
  m.del_component('P')
  m.add_component('P', pe.Param(range(num_jobs), range(num_machines), mutable=True, initialize=P_init))
  
  # costs
  def C_init(i,m):
      C = np.array([[0.5, 1.0],
                     [1.0, 2.0]])
      return C[i,k]
  
  m.del_component('C')
  m.del_component('C_index')
  m.add_component('C', pe.Param(range(num_jobs), range(num_machines), mutable=True, initialize=C_init))
  
  
  # In[81]:
  
  # variables
  # ts
  def ts_init(m, i):
      ts = np.array([[1,1,1]])
      return ts[0,i]
  
  m.del_component('ts')
  m.del_component('ts_index')
  m.add_component('ts', pe.Var(range(num_jobs), initialize=ts_init, within=pe.Reals))
  
  # x
  def x_init(m, i, k):
      x = np.zeros((num_jobs, num_machines))
      return x[i,k]
  
  m.del_component('x')
  m.del_component('x_index')
  for i in range(num_machines):
      comp_name = 'x_index_'+str(i)
      m.del_component(comp_name)
  m.add_component('x', pe.Var(range(num_jobs), range(num_machines), initialize=x_init, within=pe.Reals))
  
  # y
  def y_init(m, i, k):
      y = np.zeros((num_jobs, num_machines))
      return y[i,k]
  
  m.del_component('y')
  m.del_component('y_index')
  for i in range(num_machines):
      comp_name = 'y_index_'+str(i)
      m.del_component(comp_name)
  m.add_component('y', pe.Var(range(num_jobs), range(num_machines), initialize=y_init, within=pe.Reals))
  
  # # Create Objective function
  def f(m):
      obj=0
      for i in range(num_jobs):
          for k in range(num_machines):
              obj = obj + m.C[i,k]*m.x[i,k]
      return obj
  
  m.del_component('f')
  m.add_component('f', pe.Objective(rule=f, sense=pe.minimize))

  return m

#def main():
   
