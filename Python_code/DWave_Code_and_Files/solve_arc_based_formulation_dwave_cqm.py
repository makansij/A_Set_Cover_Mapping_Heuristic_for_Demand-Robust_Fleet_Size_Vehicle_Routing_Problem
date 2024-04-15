#!/usr/bin/env python
# coding: utf-8

import sys
sys.path.append('/usr/local/lib/python3.11/site-packages/')
import time
import dimod

from dwave.system import LeapHybridCQMSampler, DWaveSampler, EmbeddingComposite, LeapHybridSampler
from pyqubo import Array, Placeholder, Constraint

import pyomo
import pyomo.environ as pe
import numpy as np

import utils 
import generate_constraints_arc_based_dwave_pruned_cqm as gen_constr
import generate_objective_arc_based_dwave_pruned_cqm as gen_obj


def solve_arc_based(time_table, distance_matrix, dwave=False, sampler=None, find_feasible=False, penalty=4.0):
    if dwave:
        print('setting up the CQM model')
        start_time = time.time()
        cqm_model = utils.setup_model_arc_based_dwave_cqm(time_table, distance_matrix)
        #print('The dimension of the x variable is ', bqm_arc_based_model.x.shape)
        #print('generating constraints and objective')
        cqm_model = gen_constr.generate_constraints(cqm_model)
        cqm_model = gen_obj.generate_objective(cqm_model)
        end_time = time.time()
        print('finished setting up arc_based cqm model, time was ', end_time - start_time)
        setup_time = end_time-start_time
       
        if sampler == 'LeapHybridCQMSampler':
            sampler = LeapHybridCQMSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')
            sampleset = sampler.sample_cqm(cqm_model)

        elif sampler == 'DWaveSampler':
            print('converting cqm_model into bqm and adding penalty....')
            (bqm, func) = dimod.cqm_to_bqm(cqm_model, lagrange_multiplier=penalty)
            sampler = EmbeddingComposite(DWaveSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a'))
            sampleset = sampler.sample(bqm, num_reads=1000)
            print('==== STILL need to get the sampleset time ====')
            solve_time = sampleset.info['timing']['qpu_access_time']*1e-6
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
        #model = qubo_model
        #print(' the number of variables is ', len(model.variables))
        #decoded_samples = model.decode_sampleset(sampleset, feed_dict=feed_dict)
        #best_sample = min(decoded_samples, key=lambda x: x.energy)
        #broken_constr_dict = best_sample.constraints(only_broken=True)
        #objective_val = 0 #len(list(filter(lambda x: 'objective' in x, broken_constr_dict.keys())))

        find_feasible_start_time=time.time()
        if find_feasible:
            print('finding first feasible solution')
            selected_sampleset = utils.get_first_feasible_solution(cqm_model, sampleset)
            num_violated = sum([item[1] for item in cqm_model.iter_violations(selected_sampleset.sample)])
            broken_constr_dict = list(cqm_model.iter_violations(selected_sampleset.sample))
            objective_val = selected_sampleset.energy
            print("number of routes is ", objective_val)
            print("number of violated constraints is ", num_violated)
        else:
            # if we don't care about finding first feasible solution, then just grab the one with lowest energy
            selected_sampleset = sampleset.first
            objective_val = selected_sampleset.energy
            num_violated = sum([item[1] for item in cqm_model.iter_violations(selected_sampleset.sample)])
            broken_constr_dict = list(cqm_model.iter_violations(selected_sampleset.sample))
            print("number of routes is ", objective_val)
            print("number of violated constraints is ", num_violated)

        find_feasible_end_time = time.time()
        find_feasible_time = find_feasible_end_time - find_feasible_start_time
        # record the time after we call "get_first_feasible_solution", because it takes time to iterate through and find samples
        end_time = time.time()
        elapsed_time = setup_time + solve_time + find_feasible_time
        print('the total time from setup to solve was ', elapsed_time)
        # Remember there is some lazy evaluation in the sampleset, so it doesn't actually run until you request a sample
        s = 0.99
        time_to_solution = utils.get_time_to_solution(sampleset, s)
        result = (elapsed_time, objective_val, broken_constr_dict, num_violated, time_to_solution)

    else:
        print('not implemented yet')
    return cqm_model, result

# dummy
