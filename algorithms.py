import gurobipy as gp
from solver import find_bounds_for_c,solve_counterfactual_subproblem,bip_solve_knapsack, bip_solve_cover,is_cf,counterfactual_lb
from gurobipy import GRB
from time import time
from math import floor  

def run_cf(weights,costs,capacity,strong:bool,enforced_elements=[],disallowed_elements=[],constrained_set=[],parameters=[],max_deviation=0.05,epsilon=0.001,timelimit=60):#3600*2
    """ Determines a counterfactual explenation for mutable in a,b."""
    sieve = 100 # every 100th candidate value is checked in the first run to find a strong UB 
    solution,c_opt,runtime = bip_solve_cover(weights,costs,capacity)
    log = {} # This is used to log everything
    log['original_runtime'] = runtime
    starttime = time() # Used to measure timelimit

    # preprocessing
    c_min,c_max = find_bounds_for_c(weights,costs,capacity,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,max_deviation=max_deviation)
    log['c_min'] = c_min
    log['c_max'] = c_max
    log['n_subproblems'] = c_max-c_min
    incumbent_objective = GRB.INFINITY

    lb = 0
    lb_time = 0
    cuts = [] # format: [[indices to include in cut],[...]]
    cutscore = [] # format: [number of times this cut has not been tight, ...]
    iterationcounter = 0
    incumbents,lbs = {},{}
    time_per_iteration = {}
    objective_candidates,objectives = [],[]

    if is_cf(weights,costs,capacity,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,objective=c_opt):
        log['solution'] = "Solution was already CF."
        incumbent_objective = 0
        incumbent_weights = list(weights)
        incumbent_capacity = capacity
    else:
        # variables
        incumbent_weights,incumbent_capacity,incumbent_objective = None,None,GRB.INFINITY

        # This is the "sieve" iteration where we only skim across every 100th solution values to find a good UB early on
        for current_obj_candidate in range(c_max,c_min-1,-1): 
            if current_obj_candidate % sieve != 0 or current_obj_candidate == c_opt: continue
            iterationcounter += 1
            start = time()

            # Solve CF problem
            new_weights,new_capacity,new_objective,runtime,cuts,cutscore = solve_counterfactual_subproblem(weights,costs,capacity,current_obj_candidate,strong,cuts,best_known_objective=incumbent_objective,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,parameters=parameters)
            if new_objective == GRB.INFINITY: continue   

            # Track optimality status
            if new_objective < incumbent_objective:
                incumbents[current_obj_candidate] = new_objective
                incumbent_weights,incumbent_capacity,incumbent_objective = new_weights,new_capacity,new_objective
            objective_candidates.append(current_obj_candidate)
            objectives.append(new_objective)

            time_per_iteration[current_obj_candidate] = time() -start
        
            # Check termination criterium
            if incumbent_objective <= epsilon: 
                break
        log['UB after sieve'] = incumbent_objective # Note we do not compute a LB here
        
        # This is the main iteration
        for current_obj_candidate in range(c_max,c_min-1,-1): 
            if current_obj_candidate % sieve == 0 or current_obj_candidate == c_opt: continue
            iterationcounter += 1
            start = time()
            if current_obj_candidate % 20 == 0: print(int((1-(current_obj_candidate-c_min)/(c_max-c_min))*100)/100)

            # Solve CF problem
            new_weights,new_capacity,new_objective,runtime,cuts,cutscore = solve_counterfactual_subproblem(weights,costs,capacity,current_obj_candidate,cuts,best_known_objective=incumbent_objective,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,parameters=parameters)
            if new_objective == GRB.INFINITY: continue
            
            # Solve LB problem based on CF cuts
            lb_start = time()
            lb_new,lb_runtime = counterfactual_lb(weights,capacity,cuts=cuts,max_deviation=max_deviation)
            lb_time += lb_start - time()

            # Track optimality status
            if lb_new > lb: 
                lb = lb_new 
                lbs[current_obj_candidate] = lb
            if new_objective < incumbent_objective: 
                incumbent_weights,incumbent_capacity,incumbent_objective = new_weights,new_capacity,new_objective
                incumbents[current_obj_candidate] = new_objective

            # Track time
            time_per_iteration[current_obj_candidate] = time() -start
        
            # Check termination criteria
            if incumbent_objective <= lb + epsilon: 
                break

            if time() - starttime > timelimit:
                print(int(len(iterationcounter)/(c_max-c_min)*100),r"% of values searched before timelimit.")
                log['timelimit'] = True
                break
    
    # Log all potentially important information
    if incumbent_objective != GRB.INFINITY and 'timelimit' not in log: log['solved'] = True
    elif 'timelimit' in log: log['solved'] = False
    else: log['solved'] = "infeasible"
    log['Final_UB'] = incumbent_objective
    log['Final_LB'] = lb
    log['cutscore'] = cutscore
    log['total_iterations'] = iterationcounter
    if incumbent_weights != None:
        log['final_solution_weights'] = list(incumbent_weights)
        log['final_solution_capacity'] = incumbent_capacity
        log['incumbents'] = incumbents
    log['lbs'] = lbs
    log['cutscore'] = cutscore
    log['cuts'] = cuts
    log['total_time_for_LBs'] = lb_time
    log['time_per_iteration_in_s'] = time_per_iteration

    return log
        
def run_rhs_cf(weights,costs,capacity,strong:bool,enforced_elements=[],disallowed_elements=[],constrained_set=[],max_deviation=0.05,epsilon=0.001):
    """Iterates over possible RHS values to find a CF solution starting from the middle."""
    log = {} # This is used to log everything
    candidate_rhs = [capacity]
    b_max = sum(weights[item] for item in range(len(weights)) if item not in disallowed_elements)
    b_min = sum(weights[item] for item in enforced_elements)
    for index in range(1,floor(max_deviation*capacity)+1): # Note that the sequnce is chosen to start from the middle, i.e, the value of capacity
        if capacity+index <= b_max: candidate_rhs.append(capacity+index)
        if capacity+index >= b_min: candidate_rhs.append(capacity-index)
    iterationcounter = 0
    time_per_iteration = {}
    for candidate_capacity in candidate_rhs:
        iterationcounter += 1
        start = time()
        solution = is_cf(weights,costs,candidate_capacity,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,epsilon=epsilon)
        if solution:
            log['solution'] = solution
            log['Final_UB'] = abs(candidate_capacity-capacity)
            log['total_iterations'] = iterationcounter
            log['final_solution_capacity'] = candidate_capacity
            time_per_iteration[candidate_capacity] = time()-start
            log['time_per_iteration_in_s'] = time_per_iteration
            log['solved'] = True
            return log # Since we iterate over b candidate values in strictly non-decreasing order of objective, the first CF is always optimal
        time_per_iteration[candidate_capacity] = time()-start
    log['solution'] = None
    log['Final_UB'] = None
    log['total_iterations'] = iterationcounter
    log['final_solution_capacity'] = None
    log['time_per_iteration_in_s'] = time_per_iteration
    log['solved'] = False
    return log

def run_relative_cf(weights,costs,rhs,enforced_elements=[],disallowed_elements=[],constrained_set=[],max_deviation=0.05,alpha=1.05,epsilon=0.001):
    """ Calculates a relative CF via solving the corresponding Bilinear Mixed-Binary Program. 
        A value of 1.05 in alpha means that the CF solution is at most 5% more expensive, e.g., 105 instead of 100."""
    log = {} # This is used to log everything
    
    solution,c_opt,runtime = bip_solve_cover(weights,costs,rhs)
    log['original_runtime'] = runtime
    indices = list(range(len(costs)))
    
    m = gp.Model("Relative Knapsack CF")
    m.ModelSense = GRB.MINIMIZE
    m.Params.OutputFlag = 0
    
    x = m.addVars(indices,vtype=GRB.BINARY,obj=0) # Actual model variables
    a = m.addVars(indices,vtype=GRB.CONTINUOUS,lb=weights*(1-max_deviation),ub=weights*(1+max_deviation),obj=0) # Parameters to be changed
    b = m.addVar(vtype=GRB.CONTINUOUS,lb=rhs*(1-max_deviation),ub=rhs*(1+max_deviation),obj=0)
    delta_a = m.addVars(indices,vtype=GRB.CONTINUOUS,lb=0,ub=weights*max_deviation,obj=1) # These model the objective
    delta_b = m.addVar(vtype=GRB.CONTINUOUS,lb=0,ub=rhs*max_deviation,obj=1)
    
    m.addConstr(gp.quicksum(a[index]*x[index] for index in indices) >= b,name="Kp") # This is the main constraint, note a and b are variables, i.e., this is bilinear
    m.addConstrs(x[index] == 1 for index in enforced_elements) # These three enforce the favoured solution space
    m.addConstrs(x[index] == 0 for index in disallowed_elements)
    for item in constrained_set: m.addConstr(gp.quicksum(x[index] for index in item["variables"]) <= item['rhs'])
    m.addConstr(gp.quicksum(costs[index]*x[index] for index in indices) <= c_opt*alpha) # This is the relative CF
    m.addConstrs(a[index] - weights[index] <= delta_a[index] for index in indices) # These four link the objective variables
    m.addConstrs(weights[index] - a[index] <= delta_a[index] for index in indices)
    m.addConstr(b - rhs <= delta_b)
    m.addConstr(rhs - b <= delta_b)
    m.update()
    m.optimize()

    if m.status == GRB.OPTIMAL:
        log['solution'] = [index for index in indices if x[index].x > 1-epsilon]
        log['Final_UB'] = m.getObjective().getValue()
        log['final_solution_weights'] = [a[index].x  for index in indices]
        log['final_solution_capacity'] = b.x
        log['solved'] = True
        log['deviations'] = {index:(a[index].x-weights[index])  for index in indices if abs(a[index].x-weights[index]) > epsilon}
        return log
    else:
        log['solved'] = False
        log['solution'] = None
        log['Final_UB'] = None
        log['final_solution_weights'] = None
        log['final_solution_capacity'] = None
        return log