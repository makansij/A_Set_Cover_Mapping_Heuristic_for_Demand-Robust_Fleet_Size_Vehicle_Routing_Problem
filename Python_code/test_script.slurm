#!/bin/bash                                                                   
#SBATCH --ntasks=1                                                            
#SBATCH --mem-per-cpu=200G                                                    
#SBATCH --cpus-per-task=1                                                     
#SBATCH --time=8:00:00                                                        
#SBATCH --partition=largemem                                                  
#SBATCH --job-name="example=$EXAMPLE and solution method=$SOLUTION_METHOD"    
module purge                                                                  
eval "$(conda shell.bash hook)"                                               
conda activate first_mamba_session                                            
echo "example used with $EXAMPLE"                                             
python3 main.py --example $EXAMPLE --solution_method $SOLUTION_METHOD  
