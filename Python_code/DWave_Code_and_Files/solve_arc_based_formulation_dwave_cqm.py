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
from dwave.samplers import SimulatedAnnealingSampler

import utils 
import generate_constraints_arc_based_dwave_pruned_cqm as gen_constr
import generate_objective_arc_based_dwave_pruned_cqm as gen_obj


def solve_arc_based(time_table, distance_matrix, dwave=False, sampler=None, find_feasible=False, penalty=4.0, annealing_pause=False):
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

        if sampler not in ['SAS', 'LeapHybridCQMSampler','DWaveSampler']:
            raise ValueError('sampler must be in  LeapHybridCQMSampler, DWaveSampler', 'SAS')
        if sampler == 'LeapHybridCQMSampler':
            sampler = LeapHybridCQMSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a')
            sampleset = sampler.sample_cqm(cqm_model)
            solve_time = sampleset.info['run_time']*1e-6


        elif sampler == 'DWaveSampler':
            print('converting cqm_model into bqm and adding penalty....')
            print('penalty is ', penalty)
            (bqm, func) = dimod.cqm_to_bqm(cqm_model, lagrange_multiplier=penalty)
            sampler = EmbeddingComposite(DWaveSampler(token='ISIN-38fedd42f95a637d5bfa9e846fbe0e15f8378b1a'))
            print('number of variables is len(bqm.variables) =',len(bqm.variables))
            num_reads=2000
            print('trying num_reads = ',num_reads) 
            if annealing_pause:
                anneal_schedule = [[0.0, 0.0], [10.0, 0.4], [50.0, 0.4], [120, 1.0]]
                print('trying anneal_schedule = ', anneal_schedule)
                sampleset = sampler.sample(bqm, num_reads=num_reads, anneal_schedule=anneal_schedule)
            else:
                annealing_time=50 # time for a single anneal, in microseconds. default is 20 microseconds.
                print('trying annealing_time = ',annealing_time) 
                sampleset = sampler.sample(bqm, num_reads=num_reads, annealing_time=annealing_time)
            raw_solve_time=sampleset.info['timing']['qpu_sampling_time']+sampleset.info['timing']['total_post_processing_time']
            solve_time = raw_solve_time*1e-6

        elif sampler == 'SAS':
            solve_start_time = time.time()
            print('converting cqm_model into bqm and adding penalty....')
            print('penalty is ', penalty)
            
            (bqm, func) = dimod.cqm_to_bqm(cqm_model, lagrange_multiplier=penalty)
           
            sampler = SimulatedAnnealingSampler()
            num_reads=1000
            num_sweeps=1000
            #beta_schedule = [(0.0,0.0),(10.0,0.5),(110.0,0.5),(120.0,1.0)]
            print('sampling using SAS, with num_reads = ', num_reads, ' and num_sweeps=', num_sweeps)
         
            #sampleset = sampler.sample(bqm, num_reads=num_reads, num_sweeps=num_sweeps, beta_schedule = beta_schedule)
            sampleset = sampler.sample(bqm, num_reads=num_reads, num_sweeps=num_sweeps)
            solve_time = time.time() - solve_start_time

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
