# generate examples and save in examples_list_random.txt 
#sbatch Python_generate_examples.slurm

# solve examples using examples_list_random.txt 
# you could add phi and rho as arguments
while read p; do
  echo "running command python3 main_sequential.py --example $p"
  python3 main_sequential.py --example "$p" 
done < examples_list_random_test.txt

# Results analysis 
# examples_list_random="examples_list_random.txt" sbatch results_analysis.slurm
python3 results_analysis.py --examples_list examples_list_random_test.txt

