#!/usr/bin/env python
# coding: utf-8
import os
import numpy as np
import subprocess
import time

def create_slurm(Partition, memory, Time, example, phi=None, rho=None, timelimit=None, mipfocus=None, mipgap=None):
    fname='main_sequential'+'_phi='+ str(phi) + '_rho='+ str(rho) + '_timelimit=' +str(timelimit) + '_mipfocus='+ str(mipfocus) + '_mipgap=' + str(mipgap)+'.sh'
    if os.path.isfile(fname):
      os.remove(fname)
    submit_file=open(fname,'w')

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
        'echo "example = $EXAMPLE" \n',
        'echo "timelimit = $TIMELIMIT" \n',
        'echo "phi = $PHI" \n',
        'echo "rho = $RHO" \n',
        'echo "mipfocus = $MIPFOCUS" \n',
        'echo "mipgap = $MIPGAP" \n',
        'python3 main_sequential.py --example '+str(example)+'  --phi '+ str(phi) + ' --rho '+ str(rho) + ' --timelimit ' +str(timelimit) + ' --mipfocus '+ str(mipfocus) + ' --mipgap ' + str(mipgap)]

    for i in range(len(Lines)):
        submit_file.write(Lines[i])
        
    submit_file.close()
    print('file written to ', fname)
    return


os.chdir('/home1/makansi/Quantum/Python_code/DWave_Code_and_Files')

# launch  and get jobID
result = subprocess.run(['sbatch', 'Python_generate_examples.slurm'], stdout=subprocess.PIPE)
output_string = str(result.stdout)
job_ID_generate_examples = output_string[20:-1]
print('generate examples jobID is ', job_ID_generate_examples)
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
phi=[1.0]
rho=[0.5]
for example in examples_list:
    for params in params_list:
        phi, rho, timelimit, mipfocus, mipgap = parse_params(params)
        fname = create_slurm(example, phi, rho, timelimit, mipfocus, mipgap)
        # launch slurm job and get jobID
        result = subprocess.run(['sbatch', fname], stdout=subprocess.PIPE)
        output_string = str(result.stdout)
        job_ID = output_string[20:-1]
        jobs_list.append(job_ID)
        print('launched job ', job_ID)

# every 60 seconds, check if all of the examples are completed
start_time = time.time()
elapsed_time = 0
jobs_completed = {}
while elapsed_time < 86400:
    for job in jobs_list:
        result = subprocess.run(['sacct', '-j', job], stdout=subprocess.PIPE)
        output_string = result.stdout
        if 'COMPLETED' in str(output_string):
          jobs_completed.add(job)
    time.sleep(100)
    curr_time = time.time()
    elapsed_time = curr_time - start_time
    if len(jobs_completed)==len(jobs_list):
        break

print('all are completed')
# after all are completed, then run results_analysis
