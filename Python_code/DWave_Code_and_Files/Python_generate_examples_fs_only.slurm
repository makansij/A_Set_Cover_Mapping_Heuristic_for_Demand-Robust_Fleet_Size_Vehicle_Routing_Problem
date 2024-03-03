#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --mem-per-cpu=40G
#SBATCH --cpus-per-task=1
#SBATCH --time=6:00:00
#SBATCH --partition=epyc-64 
#SBATCH --job-name=Python_generate_examples
module purge
eval "$(conda shell.bash hook)"
conda activate first_mamba_session
echo "example used with $EXAMPLE"
python3 Python_generate_examples_fs_only.py 
