#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --mem-per-cpu=40G
#SBATCH --cpus-per-task=1
#SBATCH --time=6:00:00
#SBATCH --partition=epyc-64 
#SBATCH --job-name=results_analysis
module purge
eval "$(conda shell.bash hook)"
conda activate first_mamba_session
echo "examples_list file is $examples_list"
python3 results_analysis.py --examples_list $examples_list
