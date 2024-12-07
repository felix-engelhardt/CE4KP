from gurobipy import GRB
import gurobipy as gp
import numpy as np

def bip_solve_knapsack(weights,costs,capacity):
    """Simple BIP for a Knapsack instance."""
    indices = list(range(len(weights)))
    m = gp.Model("Knapsack")
    m.ModelSense = GRB.MAXIMIZE
    m.Params.OutputFlag = 0
    x = m.addVars(indices,vtype=GRB.BINARY,obj=costs)
    m.addConstr(gp.quicksum(weights[index]*x[index] for index in indices) <= capacity)  
    m.update()
    m.optimize()
    return [index for index in indices if x[index].x>0.9], m.getObjective().getValue(), m.Runtime


def find_bounds_for_c(weights,costs, capacity,enforced_elements=[],disallowed_elements=[]):
    """c_max is determined via a BIP with additional constraints based on enforced/disallowed elements
       c_min is set to the sum of the costs of all enforced elements"""
    indices = list(range(len(weights)))
    modified_weights,modified_costs,modified_capacity = weights.copy(),costs.copy(),capacity
    for index in indices:
        if index in enforced_elements:
            modified_capacity -= weights[index]
            modified_weights[index] = 0
    modified_weights = [weights[index] for index in indices if index not in disallowed_elements]
    modified_costs = [costs[index] for index in indices if index not in disallowed_elements]
    try:
        solution,c_max,runtime = bip_solve_knapsack(modified_weights,modified_costs,modified_capacity)
    except:
        c_max = - GRB.INFINITY
    c_min = sum(costs[index] for index in enforced_elements)
    if c_min > c_max: 
        print("Warning, counterfacutual solution does not exist.")
        return False
    else:
        return int(c_min),int(c_max)
    
def solve_counterfactual_subproblem(weights,costs,capacity,target_objective,best_known_objective=GRB.INFINITY,enforced_elements=[],disallowed_elements=[],max_deviation=0.05):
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
    m.addConstr(gp.quicksum(new_weights[index]*x[index] for index in indices) <= new_capacity) # Feasibility in new A,b
    m.addConstrs(x[index] == 0 for index in disallowed_elements) # Enforced parameter domains
    m.addConstrs(x[index] == 1 for index in enforced_elements)
    m.addConstrs(delta_a[index] >= new_weights[index] - weights[index] for index in indices) # Linking/Objective
    m.addConstrs(delta_a[index] >= weights[index] - new_weights[index] for index in indices)
    m.addConstr(delta_b >= new_capacity - capacity)
    m.addConstr(delta_b >= capacity - new_capacity)
    delta_A = gp.quicksum(delta_a[index] for index in indices)
    m.addConstr(delta_A+delta_b <= best_known_objective) # Cutting off solution space
    m.update()

    m.setObjective(delta_A+delta_b,GRB.MINIMIZE)
    
    optimal =  False
    counter = 0
    while not optimal:
        counter += 1
        m.optimize()
        if m.Status == GRB.INFEASIBLE: 
            print("Instance infeasible")
            return False
        incumbent_weights = [new_weights[index].x for index in indices]
        new_solution, new_objective, runtime = bip_solve_knapsack(incumbent_weights,costs,new_capacity.x)
        if new_objective > target_objective:
            m.addConstr(gp.quicksum(new_weights[index] for index in new_solution) >= new_capacity + 0.01)
        else:
            print("Solved!!")
            optimal = True
        if counter % 25 == 0: print(counter,"Current objective:",new_objective, "Maximum objective:",target_objective)
    m.optimize()

    return [new_weights[index].x for index in indices if x[index].x>0.9],new_capacity.x, m.getObjective().getValue(), m.Runtime