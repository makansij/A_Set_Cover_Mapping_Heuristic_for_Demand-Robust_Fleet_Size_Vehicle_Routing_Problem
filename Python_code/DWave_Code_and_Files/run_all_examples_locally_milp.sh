while read p; do
  echo "running example $p"
  python3 main.py --example $p --solution_method milp
done < examples_list.txt

#while IFS="" read -r p || [ -n "$example" ]
#do
#  printf ' running example %s\n' "$example"
#  #python3 main.py --example $example --solution_method milp
#done < examples_list.txt
