#!/bin/bash


for p in 1 2 3 5 10
do
  for alpha in 0.01 0.1 0.3 0.5 1.0
  do
    for penalty in 1 5 10 100
    do
      python3 main_maep_demand_graph.py --graph 8_4_1_non_homo --no-warm_start --penalty $penalty --p $p --vertex_based --no-relaxed --alpha $alpha 
    done
  done
done












