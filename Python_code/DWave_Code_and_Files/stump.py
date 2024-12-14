# Create an empty DataFrame with specific column names

qpu_df = pd.DataFrame(columns=['R101_greedy+QPU', 'R101_QPU', 'R201_greedy+QPU', 'R201_QPU'])
qpu_df['N']=[5,6,7,8,9]
qpu_df['t_greedy,R101']=[0.08, 0.074, 0.08, 0.09, 0.09]
qpu_df['t_greedy,R201']=[0.071, 0.075, 0.08, 0.11, 0.09]
qpu_df['\alpha_R101_greedy+QPU']=[0,0,10,17,33]
qpu_df['\alpha_R201_greedy+QPU']=[0,0,10,13,27]
