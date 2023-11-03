#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --mem-per-cpu=40G
#SBATCH --cpus-per-task=1
#SBATCH --time=6:00:00
#SBATCH --partition=epyc-64 
#SBATCH --job-name=example=$EXAMPLE,solution_method=$SOLUTION_METHOD
module purge
eval "$(conda shell.bash hook)"
conda activate first_mamba_session
module load gurobi/10.0.0
echo "example used with $EXAMPLE"
python3 main.py --example $EXAMPLE --solution_method $SOLUTION_METHOD
