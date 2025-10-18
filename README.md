# A Greedy Quantum Route-Generation Algorithm

Short summary: This code accompanies the paper https://arxiv.org/abs/2405.03054.

- Paper: A Greedy Quantum Route-Generation Algorithm (arXiv:2405.03054)
- Code for: <experiment/algorithm/system>
- Python: /3.12 • License: MIT/Apache-2.0 • Contact: makansij@gmail.com

## Quick Start

```bash
# clone
git clone git@github.com:makansij/A_Greedy_Quantum_Route-Generation_Algorithm.git
cd A_Greedy_Quantum_Route-Generation_Algorithm.git

# Install requirements
pip install -r requirements.txt

# Example of how to run:
python3 main_sequential.py --example example_num_customers=25_num_scenarios=1_num_types=2_i=0_solomon=r101.pickle --solution_method greedy --dwave --fs_only --penalty 4.0 --model_type CQM --sampler LeapHybridCQMSampler --threshold=0.8 --multiple_paths
