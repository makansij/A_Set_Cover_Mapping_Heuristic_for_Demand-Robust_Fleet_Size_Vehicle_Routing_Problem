#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --mem-per-cpu=4G
#SBATCH --cpus-per-task=1
#SBATCH --time=1:00:00
#SBATCH --partition=main 
#SBATCH --job-name=results_analysis
module purge
eval "$(conda shell.bash hook)"
conda activate first_mamba_session
echo "examples_list file is $examples_list"
#python3 results_analysis.py --examples_list examples_list_solomon_35_trunc.txt --out_file_name results_lines_solomon_35_trunc_drwsc.csv --solution_method drwsc
#python3 results_analysis.py --examples_list examples_list_solomon_35_trunc.txt --out_file_name results_lines_solomon_35_trunc_drwsc_dwave.csv --solution_method drwsc_dwave
#python3 results_analysis.py --examples_list examples_list_solomon_50_trunc.txt --out_file_name results_lines_solomon_50_trunc_drwsc.csv --solution_method drwsc
#python3 results_analysis.py --examples_list examples_list_solomon_50_trunc.txt --out_file_name results_lines_solomon_50_trunc_drwsc_dwave.csv --solution_method drwsc_dwave
#python3 results_analysis.py --examples_list examples_list_solomon_100_trunc.txt --out_file_name results_lines_solomon_100_trunc_drwsc.csv --solution_method drwsc
#python3 results_analysis.py --examples_list examples_list_solomon_100_trunc.txt --out_file_name results_lines_solomon_100_trunc_drwsc_dwave.csv --solution_method drwsc_dwave
#python3 results_analysis.py --examples_list examples_list_solomon_200_trunc.txt --out_file_name results_lines_solomon_200_trunc_drwsc.csv --solution_method drwsc
#python3 results_analysis.py --examples_list examples_list_solomon_200_trunc.txt --out_file_name results_lines_solomon_200_trunc_drwsc_dwave.csv --solution_method drwsc_dwave
#python3 results_analysis.py --examples_list examples_list_solomon_huge_trunc.txt --out_file_name results_lines_solomon_huge_trunc_drwsc_dwave.csv --solution_method drwsc_dwave
#python3 results_analysis.py --examples_list examples_list.txt --out_file_name results_lines_medium.csv
#python3 results_analysis.py --examples_list examples_list_solomon_50_and_above.txt --out_file_name results_lines_solomon_50_and_above.csv
#python3 results_analysis_fs_only.py --examples_list examples_list_test.txt --out_file_name results_fs_only_test_cust_insertion.csv --solution_method cust_insertion
#python3 results_analysis_fs_only.py --examples_list examples_list_test.txt --out_file_name results_fs_only_test_arc_based.csv --solution_method arc_based
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_fs_only_test_cust_insertion.csv --solution_method cust_insertion
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_fs_only_test_arc_based_SAS.csv --solution_method arc_based --sampler SAS
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_fs_only_test_arc_based_LeapHybridSampler.csv --solution_method arc_based --sampler LeapHybridSampler
# ========= DWaveSampler 
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_very_small_half.txt --solution_method arc_based --model_type CQM --sampler DWaveSampler --find_feasible --out_file_name results_arc_based_DWaveSampler_very_small_half.csv
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_very_small_half.txt --solution_method arc_based --model_type CQM --sampler DWaveSampler --find_feasible --out_file_name results_arc_based_DWaveSampler_very_small_half_annealing_pause.csv --annealing_pause
#### ==== CQM
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_small.txt --solution_method arc_based --model_type CQM --sampler LeapHybridCQMSampler --find_feasible --out_file_name results_CQM_small.csv 
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_very_small.txt --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8 --out_file_name results_greedy_CQM_very_small.csv 
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_small.txt --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8 --out_file_name results_greedy_CQM_small.csv 
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8 --out_file_name results_greedy_CQM_large.csv 
##### ======= cust insertion
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --solution_method cust_insertion  --out_file_name results_solomon_new_fs_only_cust_insertion.csv
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new.txt --out_file_name results_solomon_new_fs_only_arc_based_BQM_SAS_4.0.csv --solution_method arc_based --model_type BQM --sampler SAS  --penalty 4.0
# ========= greedy SAS 
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --solution_method arc_based --model_type CQM --sampler SAS --out_file_name results_arc_based_SAS_large.csv --find_feasible
#### greedy
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.001.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.001
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.5.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.5
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.8.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=1.0.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 1.0
###### arc_based_milp
python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_tiny.txt --out_file_name results_greedy_SAS_tiny.csv --solution_method greedy --model_type CQM --sampler SAS --multiple_paths --threshold 0.8
python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_very_small.txt --out_file_name results_greedy_SAS_very_small.csv --solution_method greedy --model_type CQM --sampler SAS --multiple_paths --threshold 0.8
python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_small.txt --out_file_name results_greedy_SAS_small.csv --solution_method greedy --model_type CQM --sampler SAS --multiple_paths --threshold 0.8
python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_greedy_SAS_large.csv --solution_method greedy --model_type CQM --sampler SAS --multiple_paths --threshold 0.8
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_small.txt --out_file_name results_greedy_small.csv --solution_method greedy --model_type CQM --sampler DWaveSampler --threshold 0.8
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_greedy_large.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --threshold 0.8
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_very_small.txt --out_file_name results_greedy_very_small.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --threshold 0.8
