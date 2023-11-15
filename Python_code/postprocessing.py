#!/usr/bin/env python
# coding: utf-8

# In[9]:


import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages') 


# In[51]:


import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
import itertools
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle
from qiskit.circuit import ParameterVector
from qiskit.quantum_info import SparsePauliOp
from qiskit.quantum_info import PauliList
from qiskit.circuit import QuantumCircuit
from qiskit.circuit.library import PauliEvolutionGate
from qiskit.opflow import I, Z, X

# In[52]:

from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter
from QAOA_MAEP_0_vehicle_routing_wo_time import * 

def postprocessing():
  #
  
