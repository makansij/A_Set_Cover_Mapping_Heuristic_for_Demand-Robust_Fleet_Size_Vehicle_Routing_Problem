#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --mem=4G
#SBATCH --cpus-per-task=1
#SBATCH --time=6:00:00
#SBATCH --partition=epyc-64 
#SBATCH --job-name=computational_pipeline
module purge
eval "$(conda shell.bash hook)"
conda activate first_mamba_session
# you could add phi and rho as arguments
#python3 computational_pipeline.py --examples_list examples_list_solomon_35_trunc.txt --solution_method drwsc
#python3 computational_pipeline.py --examples_list examples_list_solomon_35_trunc.txt --solution_method drwsc_dwave
#python3 computational_pipeline.py --examples_list examples_list_solomon_50_trunc.txt --solution_method drwsc
#python3 computational_pipeline.py --examples_list examples_list_solomon_50_trunc.txt --solution_method drwsc_dwave
#python3 computational_pipeline.py --examples_list examples_list_solomon_100_trunc.txt --solution_method drwsc
#python3 computational_pipeline.py --examples_list examples_list_solomon_100_trunc.txt --solution_method drwsc_dwave
#python3 computational_pipeline.py --examples_list examples_list_solomon_200_trunc.txt --solution_method drwsc
#python3 computational_pipeline.py --examples_list examples_list_solomon_200_trunc.txt --solution_method drwsc_dwave
#python3 computational_pipeline.py --examples_list examples_list_solomon_500_trunc.txt --solution_method drwsc
#python3 computational_pipeline.py --examples_list examples_list_solomon_500_trunc.txt --solution_method drwsc_dwave
#python3 computational_pipeline.py --examples_list examples_list_solomon_200_trunc.txt --solution_method cust_insertion --fs_only 
#python3 computational_pipeline.py --examples_list examples_list_solomon_200_trunc.txt --solution_method arc_based --fs_only 
python3 computational_pipeline.py --examples_list examples_list_solomon_25_new.txt --solution_method cust_insertion --fs_only
# 1)
python3 computational_pipeline.py --examples_list examples_list_solomon_25_new.txt --solution_method arc_based --fs_only --sampler SAS
# 1.5) 
python3 computational_pipeline.py --examples_list examples_list_solomon_25_new.txt --solution_method arc_based --fs_only --sampler LeapHybridSampler
# 2) 
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridCQMSampler
# 3) 
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridCQMSampler
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridSampler


