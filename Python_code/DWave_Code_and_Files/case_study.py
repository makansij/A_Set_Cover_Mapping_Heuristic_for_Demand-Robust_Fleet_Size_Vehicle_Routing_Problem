import utils
import main_sequential
import cloudpickle
problem_sizes=[50,100,200]
for size in problem_sizes:
    with open('example_case_study_'+str(size)+'.pickle', 'rb') as f:
        example = cloudpickle.load(f)
    dwave = True
    main_sequential.solve_example_drwsc(example, phi=None, rho=None, dwave=dwave, fleet_size_only=False)    
