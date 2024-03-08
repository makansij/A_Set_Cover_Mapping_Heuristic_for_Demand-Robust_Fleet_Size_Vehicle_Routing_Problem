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

#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --solution_method cust_insertion  --out_file_name results_solomon_25_fs_only_cust_insertion.csv
## 1) BQM + SAS, penalty=4.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_solomon_25_fs_only_arc_based_SAS_BQM_penalty=4.0.csv --solution_method arc_based  --sampler SAS --model_type BQM --penalty 4.0
## 1.5)  BQM + LeapHybridSampler, penalty=4.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_solomon_25_fs_only_arc_based_LeapHybridSampler_BQM_penalty=4.0.csv --solution_method arc_based  --sampler LeapHybridSampler --model_type BQM --penalty 4.0
## 1.5)  BQM + SAS, penalty=50.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_solomon_25_fs_only_arc_based_SAS_BQM_penalty=50.0.csv --solution_method arc_based  --sampler SAS --model_type BQM --penalty 50.0
## 1.5)  BQM + LeapHybridSampler, penalty=50.0
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_solomon_25_fs_only_arc_based_SAS_BQM_penalty=50.0.csv --solution_method arc_based  --sampler LeapHybridSampler --model_type BQM --penalty 50.0
## 2.0) CQM + LeapHybridConstrainedSampler
#python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_solomon_25_fs_only_arc_based_CQM.csv --solution_method arc_based --sampler LeapHybridConstrainedSampler --model_type CQM --penalty 4.0
# 3.0)
python3 results_analysis_fs_only.py --examples_list examples_list_solomon_25_new.txt --out_file_name results_solomon_25_fs_only_milp.csv --solution_method milp 
#
