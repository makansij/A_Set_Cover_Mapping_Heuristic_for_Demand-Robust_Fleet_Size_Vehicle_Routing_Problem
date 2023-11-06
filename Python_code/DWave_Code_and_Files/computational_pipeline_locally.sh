# generate examples and save in examples_list.txt 
#sbatch Python_generate_examples.slurm

# solve examples using examples_list.txt 
# you could add phi and rho as arguments
while read p; do
  echo "running command python3 main_sequential.py --example $p"
  python3 main_sequential.py --example "$p" 
done < examples_list.txt

# Results analysis 
# examples_list="examples_list.txt" sbatch results_analysis.slurm
#python3 results_analysis.py --examples_list examples_list.txt 

