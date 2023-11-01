while IFS="" read -r p || [ -n "$example" ]
do
  printf ' running example %s\n' "$example"
  python3 main.py --example $example --solution_method milp
done < examples_list.txt
