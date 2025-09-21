from IO import kplib_reader,write_as_json
from sys import argv
from random import seed,sample
from time import time
from algorithms import run_cf, bip_solve_cover
from statistics import mean

if __name__ == "__main__": 
    # Example execution: python3 main.py 'strongly_correlated' 50 1000 'relative' 'p' 0.05
    # Meaning: python3 main.y [instance type] [instance size] [favoured solution space] [size of mutable parameter space]
    # Instance Types: "strongly_correlated" and "uncorrelated"
    # Favoured solution space types:
    # * p positive fixations
    # * n negative fixations
    # * c constraint fixations => combinations are possible

    # parameters
    seed(0) # Hardcoded, if you change this, change the logging as well => tracked_data
    epsilon = 0.01
    strong = bool(int(argv[6]))
    favoured_solution_space_type = argv[3]
    mutable_parameter_space_size = float(argv[4])
    instance_index = int(argv[5])

    if len(favoured_solution_space_type) > 1 and strong:
        print("ERROR: Strong CFs with multiple favoured solution space types are not supported. Please choose only one of p, n or c.")

    # This captures all relevant data
    tracked_data = {"input":{'instance_type':argv[1],'instance_size':argv[2],'favoured_solution_space_types':argv[3],'mutable_parameter_space_size':argv[4],'instance_index':instance_index},"Is strong?":strong,"parameters":{"epsilon":epsilon,'strong':strong,'seed':0}}
    
    # Read in data
    if int(argv[2]) < 50:
        weights, costs, capacity = kplib_reader(argv[1], 50, 1000,instance_index)
        weights = weights[:int(argv[2])]
        costs = costs[:int(argv[2])]
        capacity = int(capacity*int(argv[2])/50)
    else:
        weights, costs, capacity = kplib_reader(argv[1], int(argv[2]), 1000,instance_index)

    # We begin with computing a nominal solution
    solution,objective,dummy = bip_solve_cover(weights,costs,capacity) 
    print("\nSolved nominal problem\nNominal solution has objective",objective,"with items",solution,"and costs",costs)

    # randomised enforcing of elements
    if 'p' in favoured_solution_space_type:
        enforced_elements = sample([item for item in range(len(weights)) if item not in solution],round(capacity/mean(weights)/10))
        print("Enforcing elements",enforced_elements,"\n")
    else:
        enforced_elements = []    
    tracked_data['enforced_elements'] = enforced_elements

    # randomised disallowal of elements
    if 'n' in favoured_solution_space_type:
        disallowed_elements = sample([item for item in range(len(weights)) if item not in enforced_elements if item in solution],round(capacity/mean(weights)/10))
        print("Disallowing elements",disallowed_elements,"\n")
    else:
        disallowed_elements = []
    tracked_data['disallowed_elements'] = disallowed_elements

    # randomised constraints on elements
    if 'c' in favoured_solution_space_type:
        constrained_set = [{'variables':sample([item for item in range(len(weights))],round(len(weights)/10)),'rhs':1}]
        print("Constraints on", constrained_set," / pick at least one.\n")
    else:
        constrained_set = []
    tracked_data['constrained_set'] = constrained_set

    timer = time()
    result = run_cf(weights,costs,capacity,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,max_deviation=mutable_parameter_space_size,epsilon=epsilon)
    tracked_data['result'] = result
    tracked_data['total_runtime_in_s'] = time()-timer
    name = str(instance_index)+'_'+str(argv[1])+'_'+str(argv[2])+'_1000_'+str(argv[3])+'_'+str(argv[4])+'_'+str(argv[5])
    tracked_data['instance'] = {'weights':list(weights),'costs':list(costs),'capacity':capacity}
    write_as_json(tracked_data,name)
    print("Finished execution for instance",name)