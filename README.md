# A Set Cover Mapping Heuristic for Demand-Robust Fleet Size Vehicle Routing Problem

Short summary: This code accompanies the paper [https://arxiv.org/abs/2405.03054](https://arxiv.org/abs/2406.07719).

- Paper: A Set Cover Mapping Heuristic for Demand-Robust Fleet Size Vehicle Routing Problem with Time Windows and Compatibility Constraints
- Code for: <experiment/algorithm/system>
- Python: /3.12 • License: MIT/Apache-2.0 • Contact: makansij@gmail.com

## Quick Start

```bash
# clone
git clone git@github.com:makansij/A_Set_Cover_Mapping_Heuristic_for_Demand-Robust_Fleet_Size_Vehicle_Routing_Problem.git
cd A_Set_Cover_Mapping_Heuristic_for_Demand-Robust_Fleet_Size_Vehicle_Routing_Problem.git

# Install requirements
pip install -r requirements.txt

# Example of how to run:
python3 main_sequential.py --example example_num_customers=25_num_scenarios=1_num_types=2_i=0_solomon=r101.pickle --solution_method drwsc
