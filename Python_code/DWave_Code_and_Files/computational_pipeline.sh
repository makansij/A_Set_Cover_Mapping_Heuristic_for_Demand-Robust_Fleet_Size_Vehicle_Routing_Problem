# generate examples and save in examples_list.txt 
sbatch Python_generate_examples.slurm

## solve examples using examples_list.txt 
## you could add phi and rho as arguments
#while read p; do
while read p; do
  echo "running command EXAMPLE="$p" sbatch main_sequential.slurm"
  EXAMPLE="$p" sbatch main_sequential.slurm
done < examples_list_random.txt
#done < params_list.txt

# Results analysis 
examples_list="examples_list_random.txt" sbatch results_analysis.slurm
