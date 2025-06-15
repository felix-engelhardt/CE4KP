from gurobipy import GRB
import gurobipy as gp

def bip_solve_knapsack(weights,costs,b:int,enforced_elements=[],disallowed_elements=[],constrained_set=[],deviate_from_solution=[],epsilon=0.001):
    """Simple BIP for a Knapsack instance. Can solve Knapsack problems with variable fixations or constrained sets.
    deviate_from_solution enforces that at least one variable to differs from a given solution."""
    indices = list(range(len(weights)))
    m = gp.Model("Knapsack Subproblem")
    m.ModelSense = GRB.MAXIMIZE
    m.Params.OutputFlag = 0
    x = m.addVars(indices,vtype=GRB.BINARY,obj=costs)
    m.addConstr(gp.quicksum(weights[index]*x[index] for index in indices) <= b)  # This is the actual Knapsack constraint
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

def bip_solve_cover(weights,costs,b:int,enforced_elements=[],disallowed_elements=[],constrained_set=[],deviate_from_solution=[],epsilon=0.001):
    """Simple BIP for a Cover instance. Exclusively used in the separation problem for general weak/strong CFs."""
    indices = list(range(len(weights)))
    m = gp.Model("Cover")
    m.ModelSense = GRB.MINIMIZE
    m.Params.OutputFlag = 0
    x = m.addVars(indices,vtype=GRB.BINARY,obj=costs)
    m.addConstr(gp.quicksum(weights[index]*x[index] for index in indices) >= b) # Cover constraint
    m.addConstrs(x[index] == 1 for index in enforced_elements) # These and the following two constraints model favoured solution spaces
    m.addConstrs(x[index] == 0 for index in disallowed_elements)
    for item in constrained_set: m.addConstr(gp.quicksum(x[index] for index in item["variables"]) <= item['rhs'])
    if deviate_from_solution != []: # This ensures that not all variables have the same assignment as in a given solution
        m.addConstr(gp.quicksum((1-x[index]) for index in deviate_from_solution) + gp.quicksum(x[index] for index in range(len(weights)) if index not in deviate_from_solution) >= 1)
    m.update()
    m.optimize()
    if m.status == GRB.OPTIMAL:
        return [index for index in indices if x[index].x>1-epsilon], m.getObjective().getValue(), m.Runtime
    else:
        return False,False,False

def is_cf(weights,costs,b:int,strong:bool,enforced_elements=[],disallowed_elements=[],constrained_set=[],epsilon=0.001,objective=False) -> bool:
    """Validates whether an instance is a CF by comparing the objective of the nominal problem with the objective of the problem constrained to the favoured solution space."""
    
    # If the problem is infeasible, we do no have a CF => return False
    try: solution,favoured_domain_objective,dummy = bip_solve_cover(weights,costs,b,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,deviate_from_solution=[],epsilon=epsilon)
    except: 
        print("Problem infeasible, no CF")
        return False 
    
    if not objective: # If no objective is given, solve the nominal problem
        dummy,objective,dummy = bip_solve_cover(weights,costs,b)
    try: solution,favoured_domain_objective,dummy = bip_solve_cover(weights,costs,b,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,deviate_from_solution=[],epsilon=epsilon)
    except: return False # If the problem is infeasible, we do no have a CF and the return value of bip_solve_cover is False
    if abs(objective-favoured_domain_objective) < epsilon and favoured_domain_objective: 
        if not strong:
            return solution # For weak CFs we are done
        else: # For strong CFs, ensure the solution is unique
            dummy,alternative_objective,dummy = bip_solve_cover(weights,costs,b,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,deviate_from_solution=solution,epsilon=epsilon)
            if abs(alternative_objective-favoured_domain_objective) < epsilon:
                return False
            else:    
                return solution
    else: return False

def find_bounds_for_c(weights,costs,b,enforced_elements=[],disallowed_elements=[],max_deviation=0.05):
    """c_max is set to maximum objective value that can be attained through varying a,b within H, and having x in D 
       c_min is set to maximum objective value that can be attained when varying all weights in favour of our solution elements"""
    if sum(weights*(1-max_deviation)) < b*(1+max_deviation): c_max = sum(costs)
    else: dummy, c_max,dummy = bip_solve_cover(weights*(1-max_deviation),costs,b*(1+max_deviation),enforced_elements=enforced_elements,disallowed_elements=disallowed_elements)
    dummy, c_min,dummy = bip_solve_cover(weights*(1+max_deviation),costs,b*(1-max_deviation),enforced_elements=enforced_elements,disallowed_elements=disallowed_elements)
    return int(c_min),int(c_max)

def solve_counterfactual_subproblem(weights,costs,b,target_objective,strong:bool,cuts=[],cutscore=[],best_known_objective=GRB.INFINITY,enforced_elements=[],disallowed_elements=[],constrained_set=[],max_deviation=0.05,parameters=[],epsilon=0.001):
    """ Solves a CF subproblem for one fixed objective values.
    max_deviation = maximum relative change to a,b in %, i.e. 0.05 -> 5%
    """
    indices = list(range(len(weights)))
    m = gp.Model("CF-Knapsack-Subproblem")
    m.Params.OutputFlag = 0
    m.Params.LazyConstraints = 1 

    # Variables
    x = m.addVars(indices,vtype=GRB.BINARY)
    new_weights = m.addVars(indices,vtype=GRB.CONTINUOUS,lb=weights*(1-max_deviation),ub=weights*(1+max_deviation))
    delta_a = m.addVars(indices,vtype=GRB.CONTINUOUS) # Variables encoding norms
    
    # Constraints
    m.addConstr(gp.quicksum(costs[index]*x[index] for index in indices) == target_objective) # Optimality
    m.addConstr(gp.quicksum(new_weights[index]*x[index] for index in indices) >= b) # Feasibility in new A,b
    m.addConstrs(x[index] == 0 for index in disallowed_elements) # Enforced parameter domains
    m.addConstrs(x[index] == 1 for index in enforced_elements)
    for item in constrained_set: m.addConstr(gp.quicksum(x[index] for index in item["variables"]) <= item['rhs'])
    m.addConstrs(delta_a[index] >= new_weights[index] - weights[index] for index in indices) # Linking/Objective
    m.addConstrs(delta_a[index] >= weights[index] - new_weights[index] for index in indices)
    m.addConstr(gp.quicksum(delta_a[index] for index in indices) <= best_known_objective) # Cutting off solution space
    y_constraints = {}
    original_y_range = range(len(cuts))
    for cutindex in original_y_range:
        if "renew_cuts" not in parameters or cutscore[cutindex] < 5:
            if sum(costs[index] for index in cuts[cutindex]) <= target_objective -1: # i.e. if the cut is required still
                y_constraints[cutindex] = m.addConstr(gp.quicksum(new_weights[index] for index in cuts[cutindex]) <= b - epsilon) # y cuts added from previous iterations

    # Objective
    m.setObjective(gp.quicksum(delta_a[index] for index in indices),GRB.MINIMIZE)
    
    optimal =  False
    counter = 0
    while not optimal:
        counter += 1
        m.optimize()
        if m.Status == GRB.INFEASIBLE: 
            return None,None, GRB.INFINITY, m.Runtime, cuts, cutscore
        incumbent_weights = [new_weights[index].x for index in indices]

        if  is_cf(incumbent_weights,costs,b,strong=strong,enforced_elements=enforced_elements,disallowed_elements=disallowed_elements,constrained_set=constrained_set,epsilon=epsilon):
            optimal = True
        else:
            reused = 0
            for cutindex in original_y_range:
                if "renew_cuts" in parameters and cutscore[cutindex] >= 5:
                    if gp.quicksum(new_weights[index].x for index in cuts[cutindex]) <= b:
                        y_constraints[cutindex] = m.addConstr(gp.quicksum(new_weights[index] for index in cuts[cutindex]) <= new_b - epsilon) # y cuts added from previous iterations
                        cutscore[cutindex] = 0
                        reused += 1
                
            new_solution, cover_objective, runtime = bip_solve_knapsack(weights=costs,costs=incumbent_weights,b=target_objective-1)
            if cover_objective > b:
                y_constraints[len(cuts)] = m.addConstr(gp.quicksum(new_weights[index] for index in new_solution) <= b - epsilon) # Since any feasible solution has cTy >= v+1
                cuts.append(new_solution)
                cutscore.append(0)
            else:
                optimal = True
                
    m.optimize()

    if m.status == GRB.OPTIMAL:
        for cutindex in range(len(cuts)):
            if "renew_cuts" not in parameters or cutscore[cutindex] < 5:
                if y_constraints[cutindex].Slack < 1e-6:
                    cutscore[cutindex] += 1
                else:
                    cutscore[cutindex] = 0

        return [new_weights[index].x for index in indices],b, m.getObjective().getValue(), m.Runtime, cuts, cutscore
    else:
        return None,None, GRB.INFINITY, m.Runtime, cuts, cutscore

def counterfactual_lb(weights,capacity,cuts=[],max_deviation=0.05,epsilon=0.001):
    """ Determines a CF lower bound for the 1-norm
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
    for cut in cuts:
        m.addConstr(gp.quicksum(new_weights[index] for index in cut) <= new_capacity - epsilon) # y cuts added from previous iterations
    m.update()

    m.setObjective(gp.quicksum(delta_a[index] for index in indices)+delta_b,GRB.MINIMIZE)
    m.optimize()

    if m.status == GRB.OPTIMAL:
        return m.getObjective().getValue(), m.Runtime
    else:
        return GRB.INFINITY, m.Runtime