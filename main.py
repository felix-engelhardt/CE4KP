from IO import kplib_reader
from solver import find_bounds_for_c,solve_counterfactual_subproblem,bip_solve_knapsack
from sys import argv
from random import seed,sample
from statistics import mean


if __name__ == "__main__":
    # Example execution: python3 main.py 'strongly_correlated' 50 1000 0
    weights, costs, capacity = kplib_reader(
        argv[1], int(argv[2]), int(argv[3]), int(argv[4])
    )

    weights, costs, capacity = weights[0:20],costs[0:20],capacity*2/5

    seed(0)

    n_fixed_elements = round(capacity/mean(weights)/5)
    fixed_elements = sample(range(len(weights)),n_fixed_elements)

    print("Fixing:",fixed_elements)

    solution,c_opt,runtime = bip_solve_knapsack(weights,costs,capacity)
    c_min,c_max = find_bounds_for_c(weights,costs, capacity,enforced_elements=fixed_elements,disallowed_elements=[])

    print("Range of objective:",c_min,c_max,"compared to",int(c_opt),"for the original problem.")
    for current_obj_candidate in range(c_max,c_min-1,-1):        
        print("Evaluating",current_obj_candidate)
        try:    
            new_weights,new_capacity,objective,runtime = solve_counterfactual_subproblem(weights,costs,capacity,target_objective=current_obj_candidate,enforced_elements=fixed_elements,disallowed_elements=[])
            print("Found feasible solution!",new_weights,new_capacity,objective)
            break
        except:
            print(current_obj_candidate,"is infeasible")