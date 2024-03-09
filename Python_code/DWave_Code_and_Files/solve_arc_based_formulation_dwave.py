#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time

from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from dwave.samplers import SimulatedAnnealingSampler
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np

import utils 
import generate_constraints_arc_based_dwave_pruned as gen_constr
import generate_objective_arc_based_dwave_pruned as gen_obj


def solve_arc_based(time_table, distance_matrix, dwave=False, sampler=None, penalty=4.0):
    if dwave:
        print('setting up the model', flush=True)
        start_time = time.time()
        bqm_arc_based_model = utils.setup_model_arc_based_dwave(time_table, distance_matrix)
        end_time = time.time()
        print('time spent on setup_model_arc_based_dwave(time_table, distance_matrix) is :', end_time-start_time, , flush=True)
        print('The dimension of the x variable is ', bqm_arc_based_model.x.shape,  flush=True)
        print('generating constraints and objective',  flush=True)
        H_constr = gen_constr.generate_constraints(bqm_arc_based_model)
        H_obj = gen_obj.generate_objective(bqm_arc_based_model)

        # Construct hamiltonian
        A = Placeholder("A")
        H = H_obj + A*H_constr
        print('compiling into a qubo model', flush=True)
        qubo_model = H.compile()
        # Get bqm
        feed_dict = {'A': penalty}
        print('converting to bqm', flush=True)
        bqm_model = qubo_model.to_bqm(feed_dict=feed_dict)

        # Ken from DWave forum says that HybridCQMSampler will handle the Lagrange parameters, etc.
        if sampler=='SAS':
            sampler_name='SAS'
            sampler = SimulatedAnnealingSampler()
        else:
            sampler_name='LeapHybridSampler'
            sampler = LeapHybridSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')
        print('using sampler ', sampler_name, flush=True)
        sampleset = sampler.sample(bqm_model) 
        end_time = time.time()
        elapsed_time = end_time - start_time
        print('finished solving arc_based using dwave, time was ', end_time - start_time, flush=True)
        if sampler_name!='SAS':
            # SAS is run locally, so the elapsed time is the same as the run_time
            print('the actual sampleset.runtime in seconds was', sampleset.info['run_time']*10e-6, flush=True)

        ## interpret the solution
        #samples_dict = list(sampleset.data())[0].sample
        #for i in range(bqm_arc_based_model.num_customers + 2):
        #    for s_ix in range(bqm_arc_based_model.num_time_values):
        #        for j in range(bqm_arc_based_model.num_customers + 2):
        #            for t_ix in range(bqm_arc_based_model.num_time_values):
        #                var_string='c'+'['+str(i)+']'+'['+str(s_ix)+']'+'['+str(j)+']'+'['+str(t_ix)+']'
        #                try:
        #                    if samples_dict[var_string]==1:
        #                        print('variable ', var_string, 'the value is ', samples_dict[var_string])
        #                except:
        #                    pass
        #                    # print('failed to find ', var_string)
        # check Number of violated constraints
        model = qubo_model
        print(' the number of variables is ', len(model.variables), flush=True)
        decoded_samples = model.decode_sampleset(sampleset, feed_dict=feed_dict)
        best_sample = min(decoded_samples, key=lambda x: x.energy)
        broken_constr_dict = best_sample.constraints(only_broken=True)
        objective_val = len(list(filter(lambda x: 'objective' in x, broken_constr_dict.keys())))
        num_violated = len(list(filter(lambda x: 'objective' not in x, broken_constr_dict.keys())))
        print("number of routes is ", objective_val, flush=True)
        print("number of violated constraints is ", num_violated, flush=True)
        
        # get time_to_solution for s = 99%
        s = 0.99
        #time_to_solution = utils.get_time_to_solution(sampleset, s)
        time_to_solution = None
        result = (elapsed_time, objective_val, broken_constr_dict, num_violated, time_to_solution)
    else:
        print('not implemented yet', flush=True)
    return bqm_model, result
   

