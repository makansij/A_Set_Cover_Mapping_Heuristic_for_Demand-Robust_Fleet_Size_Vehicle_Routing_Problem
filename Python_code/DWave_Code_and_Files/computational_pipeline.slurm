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
#python3 computational_pipeline.py --examples_list examples_list_solomon_35_one.txt --solution_method drwsc
#python3 computational_pipeline.py --examples_list examples_list_solomon_35_one.txt --solution_method drwsc_dwave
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
#python3 computational_pipeline.py --examples_list examples_list_solomon_25_new.txt --solution_method cust_insertion --fs_only
# 1) BQM + SAS, penalty=4.0
#python3 computational_pipeline.py --examples_list examples_list_solomon_new.txt --solution_method arc_based --fs_only --model_type BQM --sampler SAS  --penalty 4.0
# 1.5)  BQM + LeapHybridSampler, penalty=4.0
#python3 computational_pipeline.py --examples_list examples_list_solomon_new.txt --solution_method arc_based --fs_only --model_type BQM --sampler SAS --penalty 50.0
## 1) BQM + SAS, penalty=4.0
#python3 computational_pipeline.py --examples_list examples_list_solomon_new.txt --solution_method arc_based --fs_only --model_type BQM --sampler LeapHybridSampler  --penalty 4.0
## 1.5)  BQM + LeapHybridSampler, penalty=4.0
#python3 computational_pipeline.py --examples_list examples_list_solomon_new.txt --solution_method arc_based --fs_only --model_type BQM --sampler LeapHybridSampler --penalty 50.0
## 1.5)  BQM + SAS, penalty=50.0
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method arc_based --fs_only --model_type CQM --sampler LeapHybridCQMSampler --find_feasible
## 1.5)  BQM + LeapHybridSampler, penalty=4.0
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths # no threshold
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.05
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.1 --filter_flag
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.5 --filter_flag
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method cust_insertion --fs_only 
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8 --filter_flag
#python3 computational_pipeline.py --examples_list examples_list_one.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler  # no threshold
python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.001
python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.5
python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 1.0
## 2) CQM + LeapHybridConstrainedSampler
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method cust_insertion --fs_only 
## 3) milp
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method milp --fs_only 
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridCQMSampler
# 3) 
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridCQMSampler
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridSampler

