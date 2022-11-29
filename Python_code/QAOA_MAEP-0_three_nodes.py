#!/usr/bin/env python
# coding: utf-8

# In[1]:


from IPython.core.display import display, HTML
display(HTML("<style>.container { width:100% !important; }</style>"))


# In[2]:


import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages')


# In[3]:


import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle


# In[4]:


G = nx.Graph()
G.add_nodes_from([0, 1, 2])
G.add_edges_from([(0, 1), (1, 2), (0,2), (2, 1)])
nx.draw(G, with_labels=True, alpha=0.8, node_size=500)


# In[5]:


from qiskit import QuantumCircuit, ClassicalRegister, QuantumRegister
from qiskit import Aer, execute
from qiskit.circuit import Parameter

# Adjacency is essentially a matrix which tells you which nodes are
# connected. This matrix is given as a sparse matrix, so we need to
# convert it to a dense matrix
adjacency = nx.adjacency_matrix(G).todense()

n = G.number_of_edges() # number of links
m = 1 # number of agents
nqubits = (n**2)*m

beta = Parameter("$\\beta$")
qc_mix = QuantumCircuit(nqubits)


# ### Create each unitary separately, and then combine.
# ##### U_1 

# In[6]:

# In[8]:


def append_zz_term(qc, q1, q2, gamma):
    n = G.number_of_edges()
    qc.cx(q1, q2)
    qc.rz(2*gamma*(1/4), q2)
    qc.cx(q1,q2)  

def append_z_term(qc, q1, gamma):
    n = G.number_of_edges()
    qc.rz(2*gamma*(1-(n/2)), q1)
   
def get_cost_operator_circuit(G, gamma):
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2, n**2)
    for r_1 in range(n**2):
        for r_2 in range(n**2):
            if r_2 >= r_1:
                break
            append_zz_term(qc, r_1, r_2, gamma)
    for r in range(n**2):
        append_z_term(qc, r, gamma)
    return qc
    


# In[9]:


qc = get_cost_operator_circuit(G, np.pi / 3)  # assume gamma = np.pi / 3


# ### mixer hamiltonian

# In[10]:


def append_x_term(qc, q1, beta):
    qc.rx(2*beta, q1)

def get_mixer_operator_circuit(G, beta):
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2, n**2)
    for r in range(n**2):
        append_x_term(qc, r, beta)
    return qc


# In[11]:


qc = get_mixer_operator_circuit(G, np.pi/3)


# In[12]:


def get_qaoa_circuit(G, beta, gamma):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2, n**2)
    # first, apply a layer of Hadamards
    qc.h(range(n**2)) 
    # second, apply p alternating operators
    for i in range(p):
        qc += get_cost_operator_circuit(G,gamma[i])
        qc += get_mixer_operator_circuit(G,beta[i])
    # finally, do not forget to measure the result!
    qc.barrier(range(n**2))
    qc.measure(range(n**2), range(n**2))
    return qc


# In[13]:


qc = get_qaoa_circuit(G,[np.pi/3], [np.pi/2])


# In[14]:


# QisKit returns binaries in reverse order - so we reverse again
def invert_counts(counts):
    return {k[::-1]:v for k, v in counts.items()}


# In[15]:


backend = Aer.get_backend('qasm_simulator')
job = execute(qc, backend)
result = job.result()


# In[16]:


max_v = 0
for k,v in invert_counts(result.get_counts()).items():
#     print(k,v)
    if v > max_v:
        max_v = v
        max_k = k


# In[19]:


inverted_counts=invert_counts(result.get_counts())


# In[20]:


inverted_counts_items=list(inverted_counts.items())


# In[21]:


# Here is where we would multiply by -1 if maximizing, like as is done for MaxCut
def H_1_bar_objective(x, G):
    n = G.number_of_edges()
    part_1 = 0
    for k in range(n):
        sum_i = 0
        for i in range(n):
            r = (n*i + k)
            x_r_int = int(x[r])
            sum_i += (-1)**x_r_int
        part_1 = part_1 + sum_i
        
    part_2 = 0
    for k in range(n):
        for i_1 in range(n):
            for i_2 in range(n):
                if i_1 < i_2:
                    r_1 = (n*i_1 + k)
                    r_2 = (n*i_2 + k)
                    x_r_1_int = int(x[r_1])
                    x_r_2_int = int(x[r_2])
                    part_2 = part_2 + ((-1)**x_r_1_int)*((-1)**x_r_2_int)

    return (1-(n/2))*part_1 + (1/4)*part_2

def is_feasible(x, G):
    # Check if solution bitstring "x" is feasible (traverses all the edges).  Notice it can be more than once
    n = G.number_of_edges()
    result=True
    for k in range(n):
        # compute sum(x_(i,k)).  If =/= 1, then we missed a segment, or we served one segment twice.
        sum_k = 0
        for i in range(n):
            r = (n*i + k)
            sum_k += int(x[r])
        if sum_k != 1:
            if sum_k > 1:
                print('we visited segment k = ', k, str(int(sum_k))+ ' times ')
            if sum_k < 1:
                print('we do not visit segment k = ', k, ' at all')
            result = False
    return result


def display_bitstring(x, G):
    n = G.number_of_edges()
    display_string=''
    for i,bit in enumerate(x):
        display_string+=str(bit)
        if (i+1)%n==0:
            display_string+=' '
    return display_string


def compute_energy(counts, G):
    energy = 0
    total_counts = 0
    for meas, meas_count in counts.items():
        obj_for_meas = H_1_bar_objective(meas, G)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts




def get_black_box_objective(G,p):
    backend = Aer.get_backend('qasm_simulator')
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(G, beta, gamma)
        counts = execute(qc, backend, seed_simulator=10).result().get_counts()
        # return the energy
        return compute_energy(invert_counts(counts), G)
    return f


# In[42]:

def run_qaoa(p):
 
  # p is the number of QAOA alternating operators
  p = 5
  obj = get_black_box_objective(G, p)
  
  betas_gammas_5 = np.array([0.81069872, 2.2067517 , 0.83830696, 2.15579759, 0.37060699, 2.42068091, 6.1575306 , 2.2453419 , 3.85060091, 6.137845])
  betas_gammas_2 = np.array([0.81069872, 2.2067517 , 0.83830696, 2.15579759])
  # betas_gammas_50 = matlib.repmat(betas_gammas_5, 1, 10)
  # init_point = betas_gammas.flatten()
  # We are going to limit the number of iterations to 2500
  # res_sample = minimize(obj, betas_gammas_2, method='BFGS', options={'maxiter':2, 'disp': True})
  # res_sample = minimize(obj, betas_gammas_2, method='Nelder-Mead', options={'maxiter':200, 'disp': True})
  res_sample = minimize(obj, betas_gammas_5, method='Nelder-Mead', options={'maxiter':200, 'disp': True})
  return res_sample


# ### Run circuit with optimal parameters $\beta$ and $\gamma$ to get the corresponding counts for each bitstring

# In[43]:

def get_counts(res_sample, p):
  optimal_theta = res_sample['x']
  qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:])
  counts = invert_counts(execute(qc, backend).result().get_counts())
  return  counts


def get_histogram(G, counts):
  # optimal value = 0, and here H1 is the original objective.
  energies = defaultdict(int)
  for k, v in counts.items():
      energies[H_1_bar_objective(k, G)] += v
  
  with open("energies_p="+str(p)+'.pickle', "wb") as file_:
      cloudpickle.dump((energies), file_)
      
  x,y = zip(*energies.items())

  return x,y

# In[35]:


# sort the bins by the counts
sorted_counts=sorted(zip(x,y), key = lambda x_y:x_y[1], reverse=True)


# get the best solution:
best_cut, best_solution = min([(H_1_objective(x,G),x) for x in counts.keys()], key=itemgetter(0))
print(f"Best string: {best_solution} with objective function value: {-H_1_objective(best_solution,G)}")


