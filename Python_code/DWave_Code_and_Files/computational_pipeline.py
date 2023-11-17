#!/usr/bin/env python
# coding: utf-8
import os
import subprocess
import time
import cloudpickle
import numpy as np
import pyomo.environ as pe
import scipy.io as sp_io
import argparse
import networkx as nx
import itertools
import pyomo
import pandas as pd
import pdb
import main_sequential

def create_slurm(example, solution_method, phi=None, rho=None, timelimit=None, mipfocus=None, mipgap=None, P=None):
    if solution_method not in ['milp', 'drwsc']:
        raise ValueError('solution method must be either milp or drwsc')

    fname='main_sequential'+'_solution_method='+str(solution_method)+'_phi='+ str(phi) + '_rho='+ str(rho) + '_timelimit=' +str(timelimit) + '_mipfocus='+ str(mipfocus) + '_mipgap=' + str(mipgap)+'.sh'
    if os.path.isfile(fname):
      try:
        os.remove(fname)
      except:
        pass
    submit_file=open(fname,'w')
    Partition='epyc-64'
    memory='80G'
    Time='1:00:00'
    if 'num_customers=50' in str(example):
        memory='0'
        timelimit=3600 # 1 hour
        Time='1:00:00'
    Lines=[
        '#!/bin/sh \n',
        '#SBATCH --job-name='+str(fname)+'\n',
        '#SBATCH --partition='+Partition+' \n',
        '#SBATCH --mem='+memory+' \n',
        '#SBATCH --time='+Time +' \n',
        'module purge \n',
        'eval "$(conda shell.bash hook)" \n',
        'conda activate first_mamba_session \n',
        'module load gurobi/10.0.0 \n',
        'echo example = '+str(example) +' \n',
        'echo solution_method =' +str(solution_method)+' \n',
        'echo timelimit =' +str(timelimit)+' \n',
        'echo phi = '+str(phi)+' \n',
        'echo rho = '+str(rho)+' \n',
        'echo mipfocus = ' + str(mipfocus)+ ' \n',
        'echo mipgap = ' + str(mipgap) + ' \n',
        'python3 main_sequential.py --example '+str(example)+ ' --solution_method ' + str(solution_method)+' --phi '+ str(phi) + ' --rho '+ str(rho) + ' --timelimit ' +str(timelimit) + ' --mipfocus '+ str(mipfocus) + ' --mipgap ' + str(mipgap) + ' --P '+str(P)]

    for i in range(len(Lines)):
        submit_file.write(Lines[i])

    submit_file.close()
    print('file written to ', fname)
    return fname



if __name__ == "__main__":
    ##'python3 computational_pipeline.py  --examples_list examples_list.txt'
    parser = argparse.ArgumentParser(description='solve example given')
    parser.add_argument('--examples_list', type=str, default='', help='what examples_list? ')

    # recycle code from Python_generate_examples using zip, etc.
    #examples_list = ['example_a=1_b=20_num_customers=5_max_num_entries=5_num_scenarios=1_num_agents=5_num_types=2_prob_compat=0.1_max_wait_time=10_min_wait_time=2_min_window_duration=1_i=0_milp_result_mipfocus=1_mipgap=1.0_timelimit=10.0.pickle']
    args = parser.parse_args()
    examples_list_file_name = args.examples_list

    os.chdir('/home1/makansi/Quantum/Python_code/DWave_Code_and_Files')
    
    # launch  and get jobID
    result = subprocess.run(['sbatch', 'Python_generate_examples.slurm'], stdout=subprocess.PIPE)
    output_string = str(result.stdout)
    job_ID_generate_examples = output_string[22:-2]
    print('job_ID_generate_examples is ', job_ID_generate_examples)
    # check if it has finished
    
    # every 1 second, check if generating examples is done
    start_time = time.time()
    elapsed_time = 0
    while elapsed_time < 600:
        result = subprocess.run(['sacct', '-j', job_ID_generate_examples], stdout=subprocess.PIPE)
        output_string = result.stdout
        if 'COMPLETED' in str(output_string):
          break
        time.sleep(1)
        curr_time = time.time()
        elapsed_time = curr_time - start_time
    
    print('finished generating examples')
    
    ## process examples
    jobs_list = []

    # drwsc params
    phi_vals=[1.0]
    rho_vals=[0.5]
    drwsc_params_list = [phi_vals] + [rho_vals] 

    ## milp params
    timelimit_vals=[600]
    mipfocus_vals=[1]
    mipgap_vals=[0.3, 0.5, 0.75, 1.0]
    milp_params_list = [timelimit_vals] + [mipfocus_vals] + [mipgap_vals]

    # removing the new line characters
    with open(examples_list_file_name) as f:
        lines = [line.rstrip() for line in f] 

    for example in lines: 
         
        # solve using drwsc params
        solution_method = 'drwsc'
        drwsc_jobs_list = []
        timelimit, mipfocus, mipgap = [None, None, None]
        for drwsc_params in itertools.product(*drwsc_params_list):
            phi, rho = drwsc_params
            print('creating slurm for example ', example, ' and solution method ', solution_method, ' with parameters phi=', phi, ' rho=',rho)
            fname = create_slurm(example, solution_method, phi, rho, timelimit, mipfocus, mipgap)
            # launch slurm job and get jobID
            result = subprocess.run(['sbatch', fname], stdout=subprocess.PIPE)
            output_string = str(result.stdout)
            job_ID = output_string[22:-2]
            drwsc_jobs_list.append(job_ID)
            print('launched job ', job_ID)
   
        start_time = time.time()
        elapsed_time = 0
        drwsc_jobs_completed = {''}
        # wait until all jobs finished, and then get max P 
        while elapsed_time < 86400:
            for job in drwsc_jobs_list:
                print('job is ', job) # sacct -j 17714494 --format="State%90"
                result = subprocess.run(['sacct', '-j', job, '--format', 'State%90'], stdout=subprocess.PIPE)
                output_string = result.stdout
                if 'TIMEOUT' in str(output_string):
                  print('job ', job, ' timed out')
                  drwsc_jobs_completed.add(job)
                if 'OUT_OF_MEMORY' in str(output_string):
                  print('job ', job, ' ran out of memory')
                  drwsc_jobs_completed.add(job)
                if 'COMPLETED' in str(output_string):
                  print('job ', job, ' completed')
                  drwsc_jobs_completed.add(job)
            time.sleep(10)
            curr_time = time.time()
            elapsed_time = curr_time - start_time
            if len(drwsc_jobs_completed)==len(drwsc_jobs_list) + 1:
                break
    
        print('all drwsc jobs are completed, getting max P')
        # remove .pickle from the end
        if '.pickle' ==example[-7:]:
            example_string=example[:-7]
        P = main_sequential.get_max_P(example_string, drwsc_params_list)
        print('max P is ', P)

        # solve using milp params
        solution_method = 'milp'
        milp_jobs_list = []
        for milp_params in itertools.product(*milp_params_list):
            timelimit, mipfocus, mipgap = milp_params
            print('creating slurm for example ', example)
            fname = create_slurm(example, solution_method, phi=None, rho=None, timelimit=timelimit, mipfocus=mipfocus, mipgap=mipgap, P=P)
            # launch slurm job and get jobID
            result = subprocess.run(['sbatch', fname], stdout=subprocess.PIPE)
            output_string = str(result.stdout)
            job_ID = output_string[22:-2]
            milp_jobs_list.append(job_ID)
            print('launched job ', job_ID)
    
        # every 10 seconds, check if all of the examples are completed
        start_time = time.time()
        elapsed_time = 0
        milp_jobs_completed = {''}
        # wait until all jobs finished, and then get max P 
        while elapsed_time < 86400:
            for job in milp_jobs_list:
                print('job is ', job) # sacct -j 17714494 --format="State%90"
                result = subprocess.run(['sacct', '-j', job, '--format', 'State%90'], stdout=subprocess.PIPE)
                output_string = result.stdout
                if 'TIMEOUT' in str(output_string):
                  print('job ', job, ' timed out')
                  milp_jobs_completed.add(job)
                if 'OUT_OF_MEMORY' in str(output_string):
                  print('job ', job, ' ran out of memory')
                  milp_jobs_completed.add(job)
                if 'COMPLETED' in str(output_string):
                  print('job ', job, ' completed')
                  milp_jobs_completed.add(job)
            time.sleep(10)
            curr_time = time.time()
            elapsed_time = curr_time - start_time
            if len(milp_jobs_completed)==len(milp_jobs_list) + 1:
                break
    
    print('all milp jobs are completed')
    # after all are completed, then run results_analysis

