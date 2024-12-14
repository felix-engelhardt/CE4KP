from IO import kplib_reader,simple_CF_plot,list_to_json
from solver import find_bounds_for_c,solve_counterfactual_subproblem,bip_solve_knapsack, is_cf,counterfactual_lb
from sys import argv
from random import seed,sample
from statistics import mean
from gurobipy import GRB
from time import time

def run_cf(weights,costs,capacity,fixed_elements):

    if is_cf(weights,costs,capacity,enforced_elements=fixed_elements):
        print("Solution is already CF.")
    else:
        print("Starting to construct CF.")

        # preprocessing
        solution,c_opt,runtime = bip_solve_knapsack(weights,costs,capacity)
        c_min,c_max = find_bounds_for_c(weights,costs,capacity,enforced_elements=fixed_elements,disallowed_elements=[],max_deviation=0.05)

        # variables
        incumbent_weights,incumbent_capacity,incumbent_objective = None,None,GRB.INFINITY
        objective_candidates,objectives = [],[]
        lb = 0

        start = time()
        print("Range of objective:",c_min,c_max,"compared to",int(c_opt),"for the original problem.")
        for current_obj_candidate in range(c_max,c_min-1,-1):        
            if current_obj_candidate%25 == 0: print(current_obj_candidate)
            cuts = [] # format: [[indices to include in cut],rhs-value]
            try:    
                new_weights,new_capacity,new_objective,runtime,cuts = solve_counterfactual_subproblem(weights,capacity,cuts=cuts,max_deviation=0.05)
                lb_new,lb_runtime = counterfactual_lb(weights,capacity,costs,current_obj_candidate,cuts,enforced_elements=fixed_elements)
                if lb_new > lb: 
                    lb = lb_new 
                    print("Incumbent:",incumbent_objective,"New LB:",lb_new)
                if new_objective < incumbent_objective:
                    print("New incumbent:",new_objective, "LB:",lb)
                    incumbent_weights,incumbent_capacity,incumbent_objective = new_weights,new_capacity,new_objective
                objective_candidates.append(current_obj_candidate)
                objectives.append(new_objective)
            except:
                continue           

            if len(objective_candidates)%5 == 0:
                list_to_json(objective_candidates,"candidate_vals")
                list_to_json(objectives,"objectives")
        
            if incumbent_objective <= lb + 0.01: 
                print("Cut off due to LB")
                list_to_json(objective_candidates,"candidate_vals")
                list_to_json(objectives,"objectives")                
                break
        
        if incumbent_objective != GRB.INFINITY:
            print("Solved CF Problem. Optimal solution: a,b,objective / ",incumbent_weights,incumbent_capacity,incumbent_objective)
            print("Total time taken",time()-start)
        else:
            print("No CF exists.")
            print("Total time taken",time()-start)

if __name__ == "__main__":
    # Example execution: python3 main.py 'strongly_correlated' 50 1000 0
    weights, costs, capacity = kplib_reader(
        argv[1], int(argv[2]), int(argv[3]), int(argv[4])
    )

    # parameters
    seed(0)

    # randomised fixing of elements
    fixed_elements = sample(range(len(weights)),round(capacity/mean(weights)/5))
    print("Fixing:",fixed_elements)

    from time import time
    print("0")
    
    timer = time()
    run_cf(weights,costs,capacity,fixed_elements)
    print("Runtime:",time()-timer)