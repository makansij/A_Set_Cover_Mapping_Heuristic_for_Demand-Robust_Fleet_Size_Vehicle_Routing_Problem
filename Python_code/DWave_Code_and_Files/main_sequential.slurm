#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --mem=0
#SBATCH --cpus-per-task=1
#SBATCH --time=6:00:00
#SBATCH --partition=epyc-64 
#SBATCH --job-name=example=$EXAMPLE
module purge
eval "$(conda shell.bash hook)"
conda activate first_mamba_session
module load gurobi/10.0.0
echo "example = $EXAMPLE"
echo "timelimit = $TIMELIMIT" 
echo "phi = $PHI"
echo "rho = $RHO" 
echo "mipfocus = $MIPFOCUS"
echo "mipgap = $MIPGAP"
# you could add phi and rho as arguments
python3 main_sequential.py --example $EXAMPLE --phi $PHI --rho $RHO --timelimit $TIMELIMIT --mipfocus $MIPFOCUS --mipgap $MIPGAP
