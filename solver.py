from gurobipy import GRB
import gurobipy as gp

def bip_solve_knapsack(weights,costs,capacity,enforced_elements=[],disallowed_elements=[],constrained_set=[],deviate_from_solution=[],epsilon=0.001):
    """Simple BIP for a Knapsack instance. Can solve Knapsack problems with variable fixations or constrained sets.
    deviate_from_solution enforced at least one variable to differ from a given solution."""
    indices = list(range(len(weights)))
    m = gp.Model("Knapsack Subproblem")
    m.ModelSense = GRB.MAXIMIZE
    m.Params.OutputFlag = 0
    x = m.addVars(indices,vtype=GRB.BINARY,obj=costs)
    m.addConstr(gp.quicksum(weights[index]*x[index] for index in indices) <= capacity)  # This is the actual Knapsack constraint
    m.addConstrs(x[index] == 1 for index in enforced_elements) # These and the following two constraints model favoured solution spaces
    m.addConstrs(x[index] == 0 for index in disallowed_elements)
    for item in constrained_set: m.addConstr(gp.quicksum(x[index] for index in item["variables"]) <= item['rhs'])
    if deviate_from_solution != []: # This ensures that not all variables have the same assignment as in a given solution
        m.addConstr(gp.quicksum((1-x[index]) for index in deviate_from_solution) + gp.quicksum(x[index] for index in range(len(weights)) if index not in deviate_from_solution) >= 1)
    m.update()
    m.optimize()
    if m.status == GRB.OPTIMAL:
        return [index for index in indices if x[index].x > 1-epsilon], m.getObjective().getValue(), m.Runtime
    else:
        return False

def bip_solve_cover(weights,costs,rhs):
    """Simple BIP for a Cover instance."""
    indices = list(range(len(weights)))
    m = gp.Model("Cover")
    m.ModelSense = GRB.MINIMIZE
    m.Params.OutputFlag = 0
    x = m.addVars(indices,vtype=GRB.BINARY,obj=costs)
    m.addConstr(gp.quicksum(weights[index]*x[index] for index in indices) >= rhs)  
    m.update()
    m.optimize()
    if m.status == GRB.OPTIMAL:
        return [index for index in indices if x[index].x>0.9], m.getObjective().getValue(), m.Runtime
    else:
        return False,False,False

def is_cf(weights,costs,capacity,strong:bool,enforced_elements=[],disallowed_elements=[],constrained_set=[],enforced_set=[],epsilon=0.001,objective=False) -> bool:
    """Validates whether an instance is a CF by comparing the objective of the nominal problem with the objective of the problem constrained to the favoured solution space."""
    if not objective:
        dummy,objective,dummy = bip_solve_knapsack(weights,costs,capacity)
    solution,favoured_domain_objective,dummy = bip_solve_knapsack(weights,costs,capacity,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,deviate_from_solution=[],epsilon=epsilon)
    if abs(objective-favoured_domain_objective) < epsilon and favoured_domain_objective: 
        if not strong:
            return True # For weak CFs we are done
        else: # For strong CFs, ensure the solution is unique
            dummy,alternative_objective,dummy = bip_solve_knapsack(weights,costs,capacity,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,deviate_from_solution=solution,epsilon=epsilon)
            if abs(alternative_objective-favoured_domain_objective) < epsilon:
                return False
            else:    
                return True
    else: return False

def find_bounds_for_c(weights,costs,capacity,enforced_elements=[],disallowed_elements=[],max_deviation=0.05):
    """c_max is set to maximum objective value that can be attained through varying a,b within H, and having x in D 
       c_min is set to maximum objective value that can be attained when varying all weights in favour of our solution elements"""
    dummy, c_max,dummy = bip_solve_knapsack(weights*(1-max_deviation),costs,capacity*(1+max_deviation),enforced_elements=enforced_elements,disallowed_elements=disallowed_elements)
    modified_weights = weights.copy()
    for index in range(len(weights)):
        if index in enforced_elements:
            modified_weights[index] *= (1-max_deviation)
        else:
            modified_weights[index] *= (1+max_deviation)
    dummy, c_min,dummy = bip_solve_knapsack(modified_weights,costs,capacity*(1-max_deviation),enforced_elements=enforced_elements,disallowed_elements=disallowed_elements)
    return int(c_min),int(c_max)

def isSubsetSum(arr, sum):
    # Taken from https://www.geeksforgeeks.org/subset-sum-problem-dp-25/ 
    n = len(arr)
    prev = [False] * (sum + 1)
    curr = [False] * (sum + 1)

    # Base case: 0 can always be achieved
    prev[0] = True

    # Fill the dp table in a bottom-up manner
    for i in range(1, n + 1):
        for j in range(sum + 1):
            if j < arr[i - 1]:
                curr[j] = prev[j]
            else:
                curr[j] = prev[j] or prev[j - arr[i - 1]]
        prev = curr.copy() 
    return prev[sum]

def is_feasible_val(val,costs,enforced_elements,disallowed_elements,lp=True):
    """Check if a given value is feasible given the constraints."""
    if lp:
        m = gp.Model("Feasibility Check")
        m.Params.OutputFlag = 0
        indices = [key for key in range(len(costs)) if (key not in disallowed_elements) and (key not in enforced_elements)]
        x = m.addVars(indices,vtype=GRB.BINARY)
        m.addConstr(gp.quicksum(costs[index]*x[index] for index in indices) + gp.quicksum(costs[index] for index in enforced_elements) == val)
        m.update()
        m.optimize()
        if m.status == GRB.OPTIMAL: return True
        else: return False
    else:
        effective_costs = [int(costs[index]) for index in range(len(costs)) if (index not in disallowed_elements) and (index not in enforced_elements)]
        effective_sum = int(val - sum([costs[index] for index in enforced_elements]))
        return isSubsetSum(effective_costs,effective_sum)

def solve_counterfactual_subproblem(weights,costs,capacity,target_objective,cuts=[],cutscore=[],best_known_objective=GRB.INFINITY,enforced_elements=[],disallowed_elements=[],max_deviation=0.05,parameters=[]):
    """Currently only allows for 1-norm. TODO Add other norms
    max_deviation = maximum relative change to a,b in %, i.e. 0.05 -> 5%
    """
    indices = list(range(len(weights)))
    m = gp.Model("CF-Knapsack-Subproblem")
    m.Params.OutputFlag = 0
    m.Params.LazyConstraints = 1 

    # Variables
    x = m.addVars(indices,vtype=GRB.BINARY)
    new_weights = m.addVars(indices,vtype=GRB.CONTINUOUS,lb=weights*(1-max_deviation),ub=weights*(1+max_deviation))
    new_capacity = m.addVar(vtype=GRB.CONTINUOUS,lb=capacity*(1-max_deviation),ub=capacity*(1+max_deviation))
    delta_a = m.addVars(indices,vtype=GRB.CONTINUOUS) # Variables encoding norms
    delta_b = m.addVar(vtype=GRB.CONTINUOUS)
    
    # Constraints
    m.addConstr(gp.quicksum(costs[index]*x[index] for index in indices) == target_objective) # Optimality
    m.addConstr(gp.quicksum(new_weights[index]*x[index] for index in indices) <= new_capacity) # Feasibility in new A,b
    m.addConstrs(x[index] == 0 for index in disallowed_elements) # Enforced parameter domains
    m.addConstrs(x[index] == 1 for index in enforced_elements)
    m.addConstrs(delta_a[index] >= new_weights[index] - weights[index] for index in indices) # Linking/Objective
    m.addConstrs(delta_a[index] >= weights[index] - new_weights[index] for index in indices)
    m.addConstr(delta_b >= new_capacity - capacity)
    m.addConstr(delta_b >= capacity - new_capacity)
    m.addConstr(gp.quicksum(delta_a[index] for index in indices)+delta_b <= best_known_objective) # Cutting off solution space
    y_constraints = {}
    original_y_range = range(len(cuts))
    for cutindex in original_y_range:
        if "renew_cuts" not in parameters or cutscore[cutindex] < 5:
            y_constraints[cutindex] = m.addConstr(gp.quicksum(new_weights[index] for index in cuts[cutindex]) >= new_capacity + 0.01) # y cuts added from previous iterations

    # Objective
    m.setObjective(gp.quicksum(delta_a[index] for index in indices)+delta_b,GRB.MINIMIZE)
    
    optimal =  False
    counter = 0
    while not optimal:
        counter += 1
        m.optimize()
        if m.Status == GRB.INFEASIBLE: 
            m.write("error.lp")
            return None,None, GRB.INFINITY, m.Runtime, cuts, cutscore
        incumbent_weights = [new_weights[index].x for index in indices]

        if  is_cf(incumbent_weights,costs,new_capacity.x,enforced_elements=enforced_elements):
            optimal = True
        else:
            try:
                reused = 0
                for cutindex in original_y_range:
                    if "renew_cuts" in parameters and cutscore[cutindex] >= 5:
                        if gp.quicksum(new_weights[index].x for index in cuts[cutindex]) <= new_capacity.x:
                            y_constraints[cutindex] = m.addConstr(gp.quicksum(new_weights[index] for index in cuts[cutindex]) >= new_capacity + 0.01) # y cuts added from previous iterations
                            cutscore[cutindex] = 0
                            reused += 1
                if reused: print("reused",reused)
                else:
                    new_solution, cover_objective, runtime = bip_solve_cover(weights=costs,costs=incumbent_weights,rhs=target_objective+1)
                    y_constraints[len(cuts)] = m.addConstr(gp.quicksum(new_weights[index] for index in new_solution) >= new_capacity + 0.1) # Since any feasible solution has cTy >= v+1
                    cuts.append(new_solution)
                    cutscore.append(0)
                    print("New y-cut found at v =",target_objective)
            except:
                return None,None, GRB.INFINITY, m.Runtime, cuts, cutscore
        if counter % 10 == 0: 
            print(counter,"y generation iterations reached")
            break
    m.optimize()

    if m.status == GRB.OPTIMAL:
        for cutindex in range(len(cuts)):
            if "renew_cuts" not in parameters or cutscore[cutindex] < 5:
                if y_constraints[cutindex].Slack < 1e-6:
                    cutscore[cutindex] += 1
                else:
                    cutscore[cutindex] = 0

        return [new_weights[index].x for index in indices],new_capacity.x, m.getObjective().getValue(), m.Runtime, cuts, cutscore
    else:
        return None,None, GRB.INFINITY, m.Runtime, cuts, cutscore

def counterfactual_lb(weights,capacity,cuts=[],max_deviation=0.05,epsilon=0.001):
    """Currently only allows for 1-norm. TODO Add other norms
    max_deviation = maximum relative change to a,b in %, i.e. 0.05 -> 5%
    """
    indices = list(range(len(weights)))
    m = gp.Model("CF-Knapsack-Subproblem")
    m.Params.OutputFlag = 0
    m.Params.LazyConstraints = 1 

    # Variables
    new_weights = m.addVars(indices,vtype=GRB.CONTINUOUS,lb=weights*(1-max_deviation),ub=weights*(1+max_deviation))
    new_capacity = m.addVar(vtype=GRB.CONTINUOUS,lb=capacity*(1-max_deviation),ub=capacity*(1+max_deviation))
    delta_a = m.addVars(indices,vtype=GRB.CONTINUOUS) # Variables encoding norms
    delta_b = m.addVar(vtype=GRB.CONTINUOUS)
    
    # Constraints
    m.addConstrs(delta_a[index] >= new_weights[index] - weights[index] for index in indices) # Linking/Objective
    m.addConstrs(delta_a[index] >= weights[index] - new_weights[index] for index in indices)
    m.addConstr(delta_b >= new_capacity - capacity)
    m.addConstr(delta_b >= capacity - new_capacity)
    m.addConstrs(gp.quicksum(new_weights[index] for index in cut[0]) >= new_capacity + epsilon for cut in cuts) # y cuts added from previous iterations
    m.update()

    m.setObjective(gp.quicksum(delta_a[index] for index in indices)+delta_b,GRB.MINIMIZE)
    m.optimize()

    if m.status == GRB.OPTIMAL:
        return m.getObjective().getValue(), m.Runtime
    else:
        return GRB.INFINITY, m.Runtime