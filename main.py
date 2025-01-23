from IO import kplib_reader
from sys import argv
from random import seed,sample
from time import time
from algorithms import run_cf,run_rhs_cf,run_relative_cf
from statistics import mean

if __name__ == "__main__":
    # Example execution: python3 main.py 'strongly_correlated' 50 1000 0

    # parameters
    seed(0)
    testsetsize = 1
    epsilon = 0.0001
    strong = False

    for instance_index in range(testsetsize):
        
        print("\nStarting with instance",instance_index)
        
        # Read in data
        weights, costs, capacity = kplib_reader(argv[1], int(argv[2]), int(argv[3]),instance_index)

        # randomised fixing of elements
        enforced_elements = []#sample(range(len(weights)),round(capacity/mean(weights)/5))
        print("Enforcing to 1:",enforced_elements)

        remaining_to_sample = [index for index in range(len(weights)) if index not in enforced_elements]
        disallowed_elements = sample(remaining_to_sample,1)
        print("Enforcing to 0:",disallowed_elements)

        constrained_set = [{'variables':sample(range(len(weights)),round(capacity/mean(weights)/5)),'rhs':1,'name':"Constrained_Set"}]
        print("Constraint set",constrained_set)

        timer = time()
        name = '_'+str(argv[1])+'_'+str(argv[2])+'_'+str(argv[3])+'_'+str(argv[4])
        run_relative_cf(weights,costs,capacity,enforced_elements,disallowed_elements,max_deviation=0.05,max_objective_decrease=0.05)
        continue
        candidate_capacity =run_rhs_cf(weights,costs,capacity,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,max_deviation=0.05,epsilon=epsilon)
        #run_cf(weights,costs,capacity,enforced_elements=[],disallowed_elements=[9],name='jk_instance' ,parameters=["renew_cuts"])
        if candidate_capacity:
            print("CF found with value",abs(candidate_capacity-capacity),capacity,candidate_capacity)
        else:
            if strong:
                print("No strong CF found.")
            else:
                print("No CF found")    
        print("Runtime:",instance_index,time()-timer)


    """
    from numpy import empty
    weights = empty(10)
    costs = empty(10)
    capacity = 1 

    for index in range(len(weights)):
        costs[index] = 2**index
        weights[index] = 2**(9-index)

    costs[-1] = 0.5

    run_cf(weights,costs,capacity,enforced_elements=[],disallowed_elements=[9],name='jk_instance' ,parameters=["renew_cuts"])"""