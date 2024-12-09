from IO import kplib_reader,simple_CF_plot,list_to_json
from solver import find_bounds_for_c,solve_counterfactual_subproblem,bip_solve_knapsack, is_cf
from sys import argv
from random import seed,sample
from statistics import mean
from gurobipy import GRB

if __name__ == "__main__":
    # Example execution: python3 main.py 'strongly_correlated' 50 1000 0
    weights, costs, capacity = kplib_reader(
        argv[1], int(argv[2]), int(argv[3]), int(argv[4])
    )

    # parameters
    printout = False
    seed(0)

    # randomised fixing of elements
    n_fixed_elements = round(capacity/mean(weights)/5)
    fixed_elements = sample(range(len(weights)),n_fixed_elements)
    print("Fixing:",fixed_elements)

    # preprocessing
    solution,c_opt,runtime = bip_solve_knapsack(weights,costs,capacity)
    c_min,c_max = find_bounds_for_c(weights,costs,enforced_elements=fixed_elements,disallowed_elements=[])

    if is_cf(weights,costs,capacity,enforced_elements=fixed_elements):
        print("Solution is already CF.")
    else:
        print("Starting to construct CF.")

        # variables
        incumbent_weights,incumbent_capacity,incumbent_objective = None,None,GRB.INFINITY
        objective_candidates,objectives = [],[]

        print("Range of objective:",c_min,c_max,"compared to",int(c_opt),"for the original problem.")
        for current_obj_candidate in range(c_max,c_min-1,-1):        
            print(current_obj_candidate,len(objective_candidates))
            cuts = [] # format: [[indices to include in cut],rhs-value]
            try:    
                new_weights,new_capacity,new_objective,runtime,cuts = solve_counterfactual_subproblem(weights,costs,capacity,cuts=cuts,best_known_objective = incumbent_objective,target_objective=current_obj_candidate,enforced_elements=fixed_elements,disallowed_elements=[])
                if new_objective < incumbent_objective:
                    incumbent_weights,incumbent_capacity,incumbent_objective = new_weights,new_capacity,new_objective
                objective_candidates.append(current_obj_candidate)
                objectives.append(new_objective)
            except:
                continue           

            if len(objective_candidates)%5 == 0:
                list_to_json(objective_candidates,"candidate_vals")
                list_to_json(objectives,"objectives")
        
            if incumbent_objective == 0: 
                list_to_json(objective_candidates,"candidate_vals")
                list_to_json(objectives,"objectives")                
                break
        
        if incumbent_objective != GRB.INFINITY:
            print("Solved CF Problem. Optimal solution: a,b,objective / ",incumbent_weights,incumbent_capacity,incumbent_objective)
        else:
            print("No CF exists.")