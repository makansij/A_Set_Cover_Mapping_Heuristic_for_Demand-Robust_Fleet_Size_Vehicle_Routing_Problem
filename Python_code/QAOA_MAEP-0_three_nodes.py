#!/usr/bin/env python
# coding: utf-8

# In[3]:


from IPython.core.display import display, HTML
display(HTML("<style>.container { width:100% !important; }</style>"))


# In[4]:


import sys
sys.path.append('/Users/jordanmakansi/opt/anaconda3/lib/python3.9/site-packages')


# In[5]:


import numpy as np
import numpy.matlib as matlib
import networkx as nx
import matplotlib.pyplot as plt
from collections import defaultdict
from operator import itemgetter
from scipy.optimize import minimize
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, execute, Aer
import cloudpickle


# In[6]:


G = nx.Graph()
G.add_nodes_from([0, 1, 2])
G.add_edges_from([(0, 1), (1, 2), (0,2), (2, 1)])
nx.draw(G, with_labels=True, alpha=0.8, node_size=500)


# In[10]:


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

# In[11]:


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
    # another way to do this is to generate all possible combinations of the values between 0 and n**2-1
    for r_1 in range(n**2):
        for r_2 in range(n**2):
            if r_2 >= r_1:
                break
            append_zz_term(qc, r_1, r_2, gamma)
    for r in range(n**2):
        append_z_term(qc, r, gamma)
    return qc
    


# In[12]:


qc = get_cost_operator_circuit(G, np.pi / 3)  # assume gamma = np.pi / 3
qc.draw()


# ### mixer hamiltonian

# In[13]:


def append_x_term(qc, q1, beta):
    qc.rx(2*beta, q1)

def get_mixer_operator_circuit(G, beta):
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2, n**2)
    for r in range(n**2):
        append_x_term(qc, r, beta)
    return qc


# In[14]:


qc = get_mixer_operator_circuit(G, np.pi/3)
qc.draw()


# In[15]:


def get_qaoa_circuit(G, beta, gamma):
    assert(len(beta) == len(gamma))
    p = len(beta) # infering number of QAOA steps from the parameters passed
    n = G.number_of_edges()
    qc = QuantumCircuit(n**2,n**2)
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


# In[16]:


qc = get_qaoa_circuit(G,[np.pi/3], [np.pi/2])
# qc.draw()


# In[17]:


# QisKit returns binaries in reverse order - so we reverse again
def invert_counts(counts):
    return {k[::-1]:v for k, v in counts.items()}


# In[18]:


backend = Aer.get_backend('qasm_simulator')
job = execute(qc, backend)
result = job.result()
# print(invert_counts(result.get_counts()))


# In[19]:


max_v = 0
for k,v in invert_counts(result.get_counts()).items():
#     print(k,v)
    if v > max_v:
        max_v = v
        max_k = k


# In[20]:


max_v


# In[21]:


max_k


# In[22]:


inverted_counts=invert_counts(result.get_counts())


# In[23]:


inverted_counts_items=list(inverted_counts.items())


# In[25]:


inverted_counts_items[:20]


# In[26]:


# Here is where we would multiply by -1 if maximizing, like as is done for MaxCut
def H_1_objective(x, G):
    # Check if solution bitstring "x" is feasible (traverses all the edges).  Notice it can be more than once
    n = G.number_of_edges()
    sum_k = 0
    for k in range(n):
        # compute sum(x_(i,k)).  If =/= 1, then we missed a segment, or we served one segment twice.
        sum_i = 0
        for i in range(n):
            r = (n*i + k)
            sum_i += int(x[r])
        sum_k = sum_k + (1-sum_i)**2
    return sum_k 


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

x='011111101'
display_bitstring(x, G)


# In[27]:


is_feasible('011111101', G)


# In[28]:


# example of an ideal bitstring
H_1_objective('001010100', G)


# In[29]:


def compute_energy(counts, G):
    energy = 0
    total_counts = 0
    for meas, meas_count in counts.items():
        obj_for_meas = H_1_objective(meas, G)
        energy += obj_for_meas * meas_count
        total_counts += meas_count
    return energy / total_counts

compute_energy(invert_counts(result.get_counts()), G)


# In[31]:


def get_black_box_objective(G,p):
    backend = Aer.get_backend('qasm_simulator')
    def f(theta):
        # let's assume first half is betas, second half is gammas
        beta = theta[:p]
        gamma = theta[p:]
        qc = get_qaoa_circuit(G,beta, gamma)
        counts = execute(qc, backend, seed_simulator=10).result().get_counts()
        # return the energy
        return compute_energy(invert_counts(counts), G)
    return f


# In[32]:


# p is the number of QAOA alternating operators
p = 2
obj = get_black_box_objective(G, p)

betas_gammas_5 = np.array([0.81069872, 2.2067517 , 0.83830696, 2.15579759, 0.37060699,
       2.42068091, 6.1575306 , 2.2453419 , 3.85060091, 6.137845])
betas_gammas_2 = np.array([0.81069872, 2.2067517 , 0.83830696, 2.15579759])
# betas_gammas_50 = matlib.repmat(betas_gammas_5, 1, 10)
# init_point = betas_gammas.flatten()
# We are going to limit the number of iterations to 2500
res_sample = minimize(obj, betas_gammas_2, method='BFGS', options={'maxiter':2, 'disp': True})
res_sample


# ### Run circuit with optimal parameters $\beta$ and $\gamma$ to get the corresponding counts for each bitstring

# In[33]:


optimal_theta = res_sample['x']
qc = get_qaoa_circuit(G, optimal_theta[:p], optimal_theta[p:])
counts = invert_counts(execute(qc, backend).result().get_counts())
# counts


# In[34]:


counts


# ### Plot a histogram that counts the number of times an objective function value occurs in the bitstrings

# - x axis is bins for objective function value
# - y axis is counts

# In[35]:


energies = defaultdict(int)
for k, v in counts.items():
    energies[H_1_objective(k,G)] += v

with open("energies_p="+str(p)+'.pickle', "wb") as file_:
    cloudpickle.dump((energies), file_)
    
x,y = zip(*energies.items())
plt.bar(x,y)


# In[36]:


# get the best solution:
best_cut, best_solution = min([(H_1_objective(x,G),x) for x in counts.keys()], key=itemgetter(0))
print(f"Best string: {best_solution} with objective function value: {-H_1_objective(best_solution,G)}")

# color the graph nodes by part
colors = ['r' if best_solution[node] == '0' else 'b' for node in G]
nx.draw(G,node_color = colors, pos=nx.bipartite_layout(G, [0,1,2]))


# ### Sanity Check: C(x)=C|x>

# In[37]:


from qiskit.quantum_info import *
# get operator C for the problem Hamiltonian


# In[38]:


# tensor of two paulis
Z = Pauli('Z')
I = Pauli('I')
# p_matrix = p.to_matrix()
# print(p_matrix)

# create (0,3) edge
Z_op = Operator(Z)
I_op = Operator(I)
result = Operator.tensor(Z_op, I_op)
result = Operator.tensor(result, I_op)
result = Operator.tensor(result, Z_op)
result = Operator.tensor(result, I_op)
#print(result)
C = -1*result

# create (0,4) edge
Z_op = Operator(Z)
I_op = Operator(I)
result = Operator.tensor(Z_op, I_op)
result = Operator.tensor(result, I_op)
result = Operator.tensor(result, I_op)
result = Operator.tensor(result, Z_op)
#print(result)
C += -1*result

# create (1,3) edge
Z_op = Operator(Z)
I_op = Operator(I)
result = Operator.tensor(I_op, Z_op)
result = Operator.tensor(result, I_op)
result = Operator.tensor(result, Z_op)
result = Operator.tensor(result, I_op)
#print(result)
C += -1*result

# create (1,4) edge
Z_op = Operator(Z)
I_op = Operator(I)
result = Operator.tensor(I_op, Z_op)
result = Operator.tensor(result, I_op)
result = Operator.tensor(result, I_op)
result = Operator.tensor(result, Z_op)
#print(result)
C += -1*result

# create (2,3) edge
Z_op = Operator(Z)
I_op = Operator(I)
result = Operator.tensor(I_op, I_op)
result = Operator.tensor(result, Z_op)
result = Operator.tensor(result, Z_op)
result = Operator.tensor(result, I_op)
#print(result)
C += -1*result

# create (2,4) edge
Z_op = Operator(Z)
I_op = Operator(I)
result = Operator.tensor(I_op, I_op)
result = Operator.tensor(result, Z_op)
result = Operator.tensor(result, I_op)
result = Operator.tensor(result, Z_op)
print(result)
C += -1*result


# In[ ]:


C


# In[ ]:


## Using a different graph for this to avoid computational burden

G_test = nx.Graph()
G_test.add_nodes_from([0, 1, 2])
G_test.add_edges_from([(0, 1), (0, 2)])
nx.draw(G_test, with_labels=True, alpha=0.8, node_size=500)


# In[ ]:


def zz_term(G, r_1, r_2):
    ZZ_term = Operator(I)
    n = G.number_of_edges()
    m = 1
    Z_op = Operator(Z)
    I_op = Operator(I)    
    for r in range(n**2):
        if r in [r_1, r_2]:
            ZZ_term = Operator.tensor(ZZ_term, Z_op)        
        else:
            ZZ_term = Operator.tensor(ZZ_term, I_op)        
    return ZZ_term
    

def get_ZZ_sum(G):
    ZZ_sum = Operator(I)
    for r_1 in range(n**2):
        for r_2 in range(n**2):
            if r_2 >= r_1:
                break
            ZZ_sum += zz_term(G, r_1, r_2)
    for r in range(n**2):
        append_z_term(qc, r, gamma)
    return ZZ_sum

def get_H_1_operator(G):
#     Z_sum = get_Z_sum(G)
    ZZ_sum = get_ZZ_sum(G)
    H_1 = (n-(n**2)+(1/4)*n**3 + ((n**2)/4)) + (1-(n/2))*Z_sum + (1/4)*ZZ_sum
    return H_1

print(G_test)
# H_1 = get_H_1_operator(G)


        
# create (2,4) edge
# Z_op = Operator(Z)
# I_op = Operator(I)
# result = Operator.tensor(I_op, I_op)
# result = Operator.tensor(result, Z_op)
# result = Operator.tensor(result, I_op)
# result = Operator.tensor(result, Z_op)
# print(result)
# C += -1*result


# In[ ]:


r_1 = 1
r_2 = 1
ZZ_term = zz_term(G_test, r_1, r_2)


# In[ ]:


ZZ_term.dim


# In[ ]:




