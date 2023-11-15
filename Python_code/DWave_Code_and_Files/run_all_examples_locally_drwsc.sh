while read p; do
  echo "running command python3 main.py --example $p --solution_method drwsc"
  python3 main.py --example $p --solution_method drwsc
done < examples_num_scenarios_2.txt
