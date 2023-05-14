#!/bin/bash


for p in 1 2 
do
    python3 main_maep_demand_graph.py --graph 8_4_2_non_homo --no-warm_start --penalty 100 --p $p --vertex_based  --no-relaxed --alpha=0.01 
done












