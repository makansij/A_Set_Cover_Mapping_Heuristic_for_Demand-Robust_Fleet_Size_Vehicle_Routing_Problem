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

##### cust insertion
python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --solution_method cust_insertion  --out_file_name results_solomon_new_fs_only_cust_insertion.csv
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new.txt --out_file_name results_solomon_new_fs_only_arc_based_BQM_SAS_4.0.csv --solution_method arc_based --model_type BQM --sampler SAS  --penalty 4.0
## 1.5)  BQM + LeapHybridSampler, penalty=4.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new.txt --out_file_name results_solomon_new_fs_only_arc_based_BQM_SAS_50.0.csv --solution_method arc_based --model_type BQM --sampler SAS --penalty 50.0
## 1) BQM + SAS, penalty=4.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new.txt --out_file_name results_solomon_new_fs_only_arc_based_BQM_LHS_4.0.csv --solution_method arc_based --model_type BQM --sampler LeapHybridSampler  --penalty 4.0
## 1.5)  BQM + LeapHybridSampler, penalty=4.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new.txt --out_file_name results_solomon_new_fs_only_arc_based_BQM_LHS_50.0.csv --solution_method arc_based --model_type BQM --sampler LeapHybridSampler --penalty 50.0
## 1.5)  BQM + SAS, penalty=50.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_find_feasible_CQM.csv --solution_method arc_based --model_type CQM --sampler LeapHybridCQMSampler  --find_feasible
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths # no threshold
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.3
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.5
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.1_filter_flag.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.1 --filter_flag
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.5_filter_flag.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.5 --filter_flag
python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.8_filter_flag.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8 --filter_flag
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.1.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.1
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.05.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.5
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM_threshold=0.8.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler --multiple_paths --threshold 0.8
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler  # no threshold
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler  --threshold 0.3
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler  --threshold 0.5
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_greedy_CQM.csv --solution_method greedy --model_type CQM --sampler LeapHybridCQMSampler  --threshold 0.8

#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_fs_only_arc_based_CQM_LHCS_large_4.0.csv --solution_method arc_based --model_type CQM --sampler LeapHybridConstrainedSampler  
## 1.5)  BQM + LeapHybridSampler, penalty=4.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new.txt --out_file_name results_solomon_new_fs_only_arc_based_CQM_LHCS_4.0.csv --solution_method arc_based --model_type CQM --sampler LeapHybridConstrainedSampler 
# 2) CQM + LeapHybridConstrainedSampler
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_large_fs_only_cust_insertion.csv --solution_method cust_insertion  
# 3) milp
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_new_large.txt --out_file_name results_solomon_new_large_fs_only_milp.csv --solution_method milp  

