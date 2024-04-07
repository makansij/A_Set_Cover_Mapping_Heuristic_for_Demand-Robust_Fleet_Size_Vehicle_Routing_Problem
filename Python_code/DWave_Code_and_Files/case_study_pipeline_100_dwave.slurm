#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --mem=16G
#SBATCH --cpus-per-task=1
#SBATCH --time=6:00:00
#SBATCH --partition=epyc-64 
#SBATCH --job-name=case_study_pipeline
module purge
eval "$(conda shell.bash hook)"
conda activate first_mamba_session
# you could add phi and rho as arguments
python3 case_study_100_dwave.py 
