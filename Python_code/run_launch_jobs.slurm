#!/bin/bash

#SBATCH --ntasks=1
#SBATCH --mem-per-cpu=80G
#SBATCH --cpus-per-task=1
#SBATCH --time=8:00:00
#SBATCH --partition=epyc-64

#set path, environment variables
module purge 
eval "$(conda shell.bash hook)"
#conda activate myenv
conda activate first_mamba_session

# run program
sh launch_jobs.sh

