while read p; do
  echo "running command python3 main.py --example $p --solution_method drwsc"
  python3 main.py --example $p --solution_method drwsc
#done < examples_list.txt
done < examples_num_scenarios_3.txt

#while IFS="" read -r p || [ -n "$example" ]
#do
#  printf ' running example %s\n' "$example"
#  #python3 main.py --example $example --solution_method drwsc
#done < examples_list.txt
