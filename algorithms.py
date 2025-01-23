from IO import list_to_json
from solver import find_bounds_for_c,solve_counterfactual_subproblem,bip_solve_knapsack, is_cf,counterfactual_lb,is_feasible_val
from gurobipy import GRB
from time import time
from math import floor  

def run_cf(weights,costs,capacity,enforced_elements,disallowed_elements,name:str,parameters=[],max_deviation=0.05):
    sieve = 100 # every 100th candidate value is checked in the first run to find a strong UB 
    solution,c_opt,runtime = bip_solve_knapsack(weights,costs,capacity)

    if is_cf(weights,costs,capacity,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,objective=c_opt):
        print("Solution is already CF.")
    else:
        print("Starting to construct CF.")

        # preprocessing
        c_min,c_max = find_bounds_for_c(weights,costs,capacity,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,max_deviation=max_deviation)

        # variables
        incumbent_weights,incumbent_capacity,incumbent_objective = None,None,GRB.INFINITY
        objective_candidates,objectives = [],[]
        lb = 0
        cuts = [] # format: [[indices to include in cut],[...]]
        cutscore = [] # format: [number of times this cut has not been tight, ...]

        start = time()
        print("Range of objective:",c_min,c_max,"compared to",int(c_opt),"for the original problem.")
        for current_obj_candidate in range(c_max,c_min-1,-1): 
            if "check_feasible" in parameters:  
                if not is_feasible_val(current_obj_candidate,costs,enforced_elements,disallowed_elements): 
                    continue

            if current_obj_candidate % sieve != 0: continue

            # Solve CF problem
            new_weights,new_capacity,new_objective,runtime,cuts,cutscore = solve_counterfactual_subproblem(weights,costs,capacity,current_obj_candidate,cuts,best_known_objective=incumbent_objective,enforced_elements=enforced_elements,parameters=parameters)
            if new_objective == GRB.INFINITY: continue
            
            # Solve LB problem based on CF cuts
            lb_new,lb_runtime = counterfactual_lb(weights,capacity,cuts=[],max_deviation=max_deviation)

            # Track optimality status
            active_cuts = "("+str(len([cutindex for cutindex in range(len(cutscore)) if cutscore[cutindex] < 5]))+" active)"
            if lb_new > lb: 
                lb = lb_new 
                #print("Incumbent:",round(incumbent_objective,1),"New LB:",round(lb_new,1),"Cuts",len(cuts),active_cuts)
            if new_objective < incumbent_objective:
                print(current_obj_candidate,"New incumbent:",round(new_objective,1), "LB:",round(lb,1),"Cuts",len(cuts),active_cuts)
                incumbent_weights,incumbent_capacity,incumbent_objective = new_weights,new_capacity,new_objective
            else: 
                print(current_obj_candidate,"New solution:",round(new_objective,1), "LB:",round(lb,1),"Cuts",len(cuts),active_cuts)
            objective_candidates.append(current_obj_candidate)
            objectives.append(new_objective)
        
            # Check termination criterium
            if incumbent_objective <= lb + 0.01: 
                print("Cut off due to LB")
                list_to_json(objective_candidates,"candidate_vals"+name)
                list_to_json(objectives,"objectives"+name)                
                break
        
        for current_obj_candidate in range(c_max,c_min-1,-1): 
            if "check_feasible" in parameters:  
                if not is_feasible_val(current_obj_candidate,costs,enforced_elements,disallowed_elements): 
                    continue

            if current_obj_candidate % sieve == 0: continue

            # Solve CF problem
            new_weights,new_capacity,new_objective,runtime,cuts,cutscore = solve_counterfactual_subproblem(weights,costs,capacity,current_obj_candidate,cuts,best_known_objective=incumbent_objective,enforced_elements=enforced_elements,parameters=parameters)
            if new_objective == GRB.INFINITY: continue
            
            # Solve LB problem based on CF cuts
            lb_new,lb_runtime = counterfactual_lb(weights,capacity,cuts=[],max_deviation=max_deviation)

            # Track optimality status
            active_cuts = "("+str(len([cutindex for cutindex in range(len(cutscore)) if cutscore[cutindex] < 5]))+" active)"
            if lb_new > lb: 
                lb = lb_new 
                #print("Incumbent:",round(incumbent_objective,1),"New LB:",round(lb_new,1),"Cuts",len(cuts),active_cuts)
            if new_objective < incumbent_objective:
                print(current_obj_candidate,"New incumbent:",round(new_objective,1), "LB:",round(lb,1),"Cuts",len(cuts),active_cuts)
                incumbent_weights,incumbent_capacity,incumbent_objective = new_weights,new_capacity,new_objective
            objective_candidates.append(current_obj_candidate)
            objectives.append(new_objective)
        
            # Check termination criterium
            if incumbent_objective <= lb + 0.01: 
                print("Cut off due to LB")
                list_to_json(objective_candidates,"candidate_vals"+name)
                list_to_json(objectives,"objectives"+name)                
                break
        
        if incumbent_objective != GRB.INFINITY:
            print("Solved CF Problem. Optimal solution: a,b,objective,v / ",incumbent_weights,incumbent_capacity,incumbent_objective,current_obj_candidate)
            print("Total time taken",time()-start, "Total cuts taken",len(cuts))
            list_to_json(objective_candidates,"candidate_vals"+name)
            list_to_json(objectives,"objectives"+name)  
        else:
            print("No CF exists.")
            print("Total time taken",time()-start,"Total cuts taken",len(cuts))
            list_to_json(objective_candidates,"candidate_vals"+name)
            list_to_json(objectives,"objectives"+name)  

def run_rhs_cf(weights,costs,capacity,strong:bool,enforced_elements=[],disallowed_elements=[],constrained_set=[],max_deviation=0.05,epsilon=0.001):
    """Iterates over possible RHS values to find a CF solution starting from the middle."""
    candidate_rhs = [capacity]
    b_max = sum(weights[item] for item in range(len(weights)) if item not in disallowed_elements)
    b_min = sum(weights[item] for item in enforced_elements)
    for index in range(1,floor(max_deviation*capacity)+1): # Note that the sequnce is chosen to start from the middle, i.e, the value of capacity
        if capacity+index <= b_max: candidate_rhs.append(capacity+index)
        if capacity+index >= b_min: candidate_rhs.append(capacity-index)
    for candidate_capacity in candidate_rhs:
        if is_cf(weights,costs,candidate_capacity,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,epsilon=epsilon):
            if strong: print("Strong CF found with value",abs(candidate_capacity-capacity))
            else: print("CF found with value",abs(candidate_capacity-capacity))
            return candidate_capacity # Since we iterate over b candidate values in strictly non-decreasing order of objective, the first CF is always optimal
    return False