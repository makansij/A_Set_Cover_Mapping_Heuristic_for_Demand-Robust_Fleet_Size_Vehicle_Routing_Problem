import utils
import main_sequential
import cloudpickle
size=200
with open('example_case_study_'+str(size)+'.pickle', 'rb') as f:
    example = cloudpickle.load(f)
dwave = False
main_sequential.solve_example_drwsc(example, phi=None, rho=None, dwave=dwave, fleet_size_only=False)    
