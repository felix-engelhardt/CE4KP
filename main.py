from IO import kplib_reader,write_as_json
from sys import argv
from random import seed,sample
from time import time
from algorithms import run_cf,run_rhs_cf,run_relative_cf
from statistics import mean

if __name__ == "__main__":
    # Example execution: python3 main.py 'strongly_correlated' 50 1000 'relative' 'p' 0.05
    # Meaning: python3 main.y [instance type] [instance size] [instance value range] [cf type] [favoured solution space] [size of mutable parameter space]
    # Instance Types: "strongly_correlated" and "uncorrelated"
    # Solver Types: 
    # * 'default' (weak/strong CF for A,b mutable), 
    # * 'rhs' (weak/strong CF for only b mutable) 
    # * 'relative' (relative CF for A,b mutable)
    # Favoured solution space types:
    # * p positive fixations
    # * n negative fixations
    # * c constraint fixations => combinations are possible

    # parameters
    seed(0) # Hardcoded, if you change this, change the logging as well => tracked_data
    testsetsize = 20 # This is hardcoded for the computational study
    epsilon = 0.0001
    strong = False
    favoured_solution_space_type = argv[5]
    mutable_parameter_space_size = float(argv[6])

    for instance_index in range(testsetsize):
        print("\nStarting with instance",instance_index)
        
        # This captures all relevant data
        tracked_data = {"input":{'instance_type':argv[1],'instance_size':argv[2],'instance_values_range':argv[3],'CF type':argv[4],'favoured_solution_space_types':argv[5],'mutable_parameter_space_size':argv[6],'instance_index':instance_index},"parameters":{"epsilon":epsilon,"testsetsize":testsetsize,'strong':strong,'seed':0}}
        
        # Read in data
        weights, costs, capacity = kplib_reader(argv[1], int(argv[2]), int(argv[3]),instance_index)

        # randomised enforcing of elements
        if 'p' in favoured_solution_space_type:
            if 'n' not in favoured_solution_space_type: fraction = 5
            else: fraction = 10
            enforced_elements = sample(range(len(weights)),round(capacity/mean(weights)/fraction))
        else:
            enforced_elements = []    
        tracked_data['enforced_elements'] = enforced_elements

        # randomised disallowal of elements
        if 'n' in favoured_solution_space_type:
            if 'p' not in favoured_solution_space_type: fraction = 5
            else: fraction = 10
            remaining_to_sample = [index for index in range(len(weights)) if index not in enforced_elements]
            disallowed_elements = sample(remaining_to_sample,round(capacity/mean(weights)/fraction))
        else:
            disallowed_elements = []
        tracked_data['disallowed_elements'] = disallowed_elements

        # randomised constraints on elements
        if 'c' in favoured_solution_space_type:
            if ('p' in favoured_solution_space_type) or ('n' in favoured_solution_space_type): fraction = 10
            else: fraction = 5
            constrained_set = [{'variables':sample(range(len(weights)),round(capacity/mean(weights)/fraction)),'rhs':1}]
        else:
            constrained_set = []
        tracked_data['constrained_set'] = constrained_set

        timer = time()
        if str(argv[4]) == 'default':
            result = run_cf(weights,costs,capacity,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,max_deviation=mutable_parameter_space_size,epsilon=epsilon)
        elif str(argv[4]) == 'rhs':
            result = run_rhs_cf(weights,costs,capacity,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,max_deviation=mutable_parameter_space_size,epsilon=epsilon)
        elif str(argv[4]) == 'relative':
            result = run_relative_cf(weights,costs,capacity,enforced_elements,disallowed_elements,constrained_set=constrained_set,max_deviation=mutable_parameter_space_size,alpha=1.1)
        else:
            print("Enter valid solver type: default, rhs or relative")
        tracked_data['result'] = result
        tracked_data['total_runtime_in_s'] = time()-timer
        name = str(instance_index)+'_'+str(argv[1])+'_'+str(argv[2])+'_'+str(argv[3])+'_'+str(argv[4])+'_'+str(argv[5])+'_'+str(argv[6])
        tracked_data['instance'] = {'weights':list(weights),'costs':list(costs),'capacity':capacity}
        write_as_json(tracked_data,name)