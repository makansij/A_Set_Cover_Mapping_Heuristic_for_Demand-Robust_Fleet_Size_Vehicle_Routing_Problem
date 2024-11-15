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
# ========= for testing small number of examples
#python3 computational_pipeline.py --examples_list examples_list_one.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler  # no threshold
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.001
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.5
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 1.0
# ========= DWaveSampler 
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_small.txt --solution_method arc_based --fs_only --model_type CQM --sampler DWaveSampler 
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_small.txt --solution_method greedy --fs_only --model_type CQM --sampler DWaveSampler --multiple_paths --threshold 0.8
#### 2 ========) CQM 
# tiny
python3 computational_pipeline.py --examples_list examples_list_solomon_new_tiny.txt --solution_method arc_based --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --find_feasible 
python3 computational_pipeline.py --examples_list examples_list_solomon_new_very_small.txt --solution_method arc_based --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --find_feasible 
## very small
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_very_small.txt --solution_method arc_based --fs_only --model_type CQM --sampler LeapHybridCQMSampler  --find_feasible 
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_very_small.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
##  small
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_small.txt --solution_method arc_based --fs_only --model_type CQM --sampler LeapHybridCQMSampler  --find_feasible 
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_small.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
##  large
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method arc_based --fs_only --model_type CQM --sampler LeapHybridCQMSampler  --find_feasible 
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
##  very large
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_very_large.txt --solution_method arc_based --fs_only --model_type CQM --sampler LeapHybridCQMSampler  --find_feasible 
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_very_large.txt --solution_method greedy --fs_only --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large_and_very_large.txt --solution_method arc_based --fs_only --model_type CQM --sampler DWaveSampler  --find_feasible
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large_and_very_large.txt --solution_method greedy --fs_only --model_type CQM --sampler DWaveSampler --multiple_paths --threshold 0.8
## 3) arc_based_milp
#python3 computational_pipeline.py --examples_list examples_list_solomon_new_large_and_very_large.txt --solution_method arc_based_milp --fs_only 
# 3) 
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridCQMSampler
#python3 computational_pipeline.py --examples_list examples_list_small.txt --solution_method arc_based --fs_only --sampler LeapHybridSampler
