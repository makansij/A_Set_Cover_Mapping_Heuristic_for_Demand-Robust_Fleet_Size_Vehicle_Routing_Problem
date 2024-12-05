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

def create_slurm_fs_only(example, solution_method, sampler='LeapHybridSampler', penalty=None, model_type='BQM', find_feasible=False, multiple_paths=False, threshold=None, mpi_flag=False, filter_flag=False, ignore_setup_time=False, annealing_pause=False):
    if solution_method not in ['arc_based','arc_based_milp','cust_insertion','milp','greedy']:
        raise ValueError('solution method must be either milp, arc_based or cust_insertion')

    fname='main_seq_fs_only'+'_e='+str(example)+'_sm='+str(solution_method)+'_sampler='+str(sampler)+'_penalty='+str(penalty)+'.sh'
    if os.path.isfile(fname):
      try:
        os.remove(fname)
      except:
        pass
    submit_file=open(fname,'w')
    Partition='main'
    memory='20G'  # this just calls DWave so it shouldn't need much memory, right?
    Time='0:40:00' # for small examples, should only need 40 minutes
    if 'num_customers=25' in str(example):
        memory='40G'
        Time='1:00:00'
    if 'num_customers=35' in str(example):
        memory='40G'
        Time='1:00:00'
    if 'num_customers=50' in str(example):
        memory='40G'
        timelimit=7200 # 2 hours
        Time='2:00:00' # 1 hour was not enough: see slurm-27417178.out, and slurm-27417185.out
    if 'num_customers=100' in str(example):
        memory='80G'
        timelimit=7200 # 2 hours
        Time='3:00:00' # 3 hours was not enough for neither CQM arc based, nor greedy:  see slurm-22866842.out, and slurm-22866847.out
    if 'num_customers=200' in str(example):
        memory='80G'
        timelimit=7200 # 2 hours
        Time='3:00:00'
    if find_feasible:
        find_feasible_str=' --find_feasible'
    else:
        find_feasible_str=' --no-find_feasible'
    if multiple_paths:
        multiple_paths_str=' --multiple_paths'
    else:
        multiple_paths_str=''
    if threshold:
        threshold_str=' --threshold ' + str(threshold)
    else:
        threshold_str=''
    if mpi_flag:
        mpi_flag_str=' --mpi_flag '
    else:
        mpi_flag_str=' --no-mpi_flag'
    if annealing_pause:
        annealing_pause_str=' --annealing_pause '
    else:
        annealing_pause_str=' --no-annealing_pause'
    if filter_flag:
        filter_flag_str=' --filter_flag '
    else:
        filter_flag_str=' --no-filter_flag'
    if ignore_setup_time:
        ignore_setup_time_str=' --ignore_setup_time '
    else:
        ignore_setup_time_str=' --no-ignore_setup_time'
    if penalty:
        penalty_str=' --penalty ' + str(penalty)
    else:
        penalty_str=''

    Lines=[
        '#!/bin/sh \n',
        '#SBATCH --job-name='+str(fname)+'\n',
        '#SBATCH --partition='+Partition+' \n',
        '#SBATCH --mem='+memory+' \n',
        '#SBATCH --time='+Time +' \n',
        'module purge \n',
        'eval "$(conda shell.bash hook)" \n',
        'conda activate first_mamba_session_clone \n',
        'module load gurobi/10.0.0 \n',
        'echo example = '+str(example) +' \n',
        'echo solution_method =' +str(solution_method)+' \n',
        'python3 main_sequential.py --example '+str(example) + ' --solution_method ' + str(solution_method)+' --model_type ' + str(model_type)+ ' --fs_only' + ' --dwave' + ' --sampler ' + str(sampler)+ str(penalty_str)+ str(find_feasible_str)+ str(multiple_paths_str)+ str(threshold_str)+ str(mpi_flag_str)+ str(annealing_pause_str) + str(filter_flag_str) + str(ignore_setup_time_str)]

    for i in range(len(Lines)):
        submit_file.write(Lines[i])

    submit_file.close()
    print('file written to ', fname)
    return fname


def create_slurm_run_example(example, solution_method=''):
    fname='run_example_'+'_e='+str(example)+'.sh'
    if os.path.isfile(fname):
      try:
        os.remove(fname)
      except:
        pass
    submit_file=open(fname,'w')
    Partition='epyc-64'
    memory='40G'
    Time='24:00:00'
    if 'num_customers=50' in str(example):
        memory='40G'
        timelimit=7200 # 2 hours
        Time='8:00:00'
        Partition='epyc-64'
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
        'python3 run_example.py --example '+str(example)+ ' --solution_method ' + str(solution_method)]

    for i in range(len(Lines)):
        submit_file.write(Lines[i])

    submit_file.close()
    print('file written to ', fname)
    return fname



if __name__ == "__main__":
    ##'python3 computational_pipeline.py  --examples_list examples_list.txt'
    parser = argparse.ArgumentParser(description='solve example given')
    parser.add_argument('--examples_list', type=str, default='', help='what examples_list? ')
    parser.add_argument('--solution_method', type=str, default='', help='what solution_method ')
    parser.add_argument('--fs_only', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--find_feasible', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--sampler', type=str, default='LeapHybridSampler', help='what type of sampler?')
    parser.add_argument('--penalty', type=float, default=None, help='what penalty to use? (only relevant for BQM model)')
    parser.add_argument('--model_type', type=str, default='BQM', help='what model type?')
    parser.add_argument('--multiple_paths', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--mpi_flag', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--filter_flag', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--ignore_setup_time', action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument('--threshold', type=float, default=None, help='what value for the threshold to use?')
    parser.add_argument('--annealing_pause', action=argparse.BooleanOptionalAction, default=False)

    # recycle code from Python_generate_examples using zip, etc.
    #examples_list = ['example_a=1_b=20_num_customers=5_max_num_entries=5_num_scenarios=1_num_agents=5_num_types=2_prob_compat=0.1_max_wait_time=10_min_wait_time=2_min_window_duration=1_i=0_milp_result_mipfocus=1_mipgap=1.0_timelimit=10.0.pickle']
    args = parser.parse_args()
    examples_list_file_name = args.examples_list
    solution_method = args.solution_method
    fs_only = args.fs_only
    penalty = args.penalty
    sampler = args.sampler
    find_feasible = args.find_feasible
    model_type = args.model_type
    multiple_paths = args.multiple_paths
    threshold = args.threshold
    mpi_flag = args.mpi_flag
    filter_flag = args.filter_flag
    ignore_setup_time = args.ignore_setup_time
    annealing_pause = args.annealing_pause

    if solution_method not in ['', 'milp', 'drwsc','drwsc_dwave', 'arc_based','arc_based_milp', 'cust_insertion', 'greedy']:
        raise ValueError('solution method must be either [\'\', milp, drwsc, drwsc_dwave, arc_based_milp, arc_based, cust_insertion, greedy]')

    os.chdir('/home1/makansi/Quantum/Python_code/DWave_Code_and_Files')
    
    # launch  and get jobID
    #if fs_only:
    #  result = subprocess.run(['sbatch', 'Python_generate_examples_fs_only.slurm'], stdout=subprocess.PIPE)
    result = subprocess.run(['sbatch', 'Python_generate_examples.slurm'], stdout=subprocess.PIPE)
    output_string = str(result.stdout)
    job_ID_generate_examples = output_string[22:-2]
    print('job_ID_generate_examples is ', job_ID_generate_examples)
    # check if it has finished
    
    # every 1 second, check if generating examples is done
    start_time = time.time()
    elapsed_time = 0
    while elapsed_time < 3600:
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

    # removing the new line characters
    with open(examples_list_file_name) as f:
        lines = [line.rstrip() for line in f] 

    if fs_only:
        for example in lines: 
             
            print('creating slurm for example ', example, ' for fleet size only ')
            fname = create_slurm_fs_only(example, solution_method, sampler=sampler, penalty=penalty, model_type=model_type, find_feasible=find_feasible, multiple_paths=multiple_paths, threshold=threshold, mpi_flag=mpi_flag, filter_flag=filter_flag, ignore_setup_time=ignore_setup_time, annealing_pause=annealing_pause)
            # launch slurm job and get jobID
            result = subprocess.run(['sbatch', fname], stdout=subprocess.PIPE)
            output_string = str(result.stdout)
            job_ID = output_string[22:-2]
            print('job ID for example '+ example + ' solved with solution method ', solution_method, ' and model_type =', model_type,  ' is  ' + job_ID)
            jobs_list.append(job_ID)
            print('sleeping for 30 seconds to prevent I/O issues')
            time.sleep(30)

    else:
        for example in lines: 
             
            print('creating slurm for example ', example)
            fname = create_slurm_run_example(example, solution_method)
            # launch slurm job and get jobID
            result = subprocess.run(['sbatch', fname], stdout=subprocess.PIPE)
            output_string = str(result.stdout)
            job_ID = output_string[22:-2]
            jobs_list.append(job_ID)

    print('all example are completed')
    # after all are completed, then run results_analysis

