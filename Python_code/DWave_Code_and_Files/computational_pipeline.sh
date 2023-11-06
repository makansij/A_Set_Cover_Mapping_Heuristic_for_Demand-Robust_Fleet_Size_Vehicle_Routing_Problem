# generate examples and save in examples_list.txt 
sbatch Python_generate_examples.slurm

# solve examples using examples_list.txt 
while read p; do
  echo "running command EXAMPLE="$p" sbatch main_sequential.slurm"
  EXAMPLE="$p" sbatch main_sequential.slurm
done < examples_list.txt

# 
