import networkx as nx
import matplotlib.pyplot as plt
import gurobipy as gp
from gurobipy import GRB


# Build graph
G = nx.DiGraph()
edges = [
    (1,2,4,2),(1,3,2,3),(2,4,2,2),(2,5,3,5),(3,5,4,1),(3,6,2,4),
    (4,7,3,2),(4,8,2,4),(5,8,1,2),(5,9,5,3),(6,9,2,2),(6,10,4,4),
    (7,11,2,1),(8,11,3,2),(8,12,2,3),(9,12,2,2),(10,12,1,3),
    (2,3,2,1),(5,6,3,2),(7,8,1,1),(9,10,2,2),(11,12,1,1)
]


def csp_mip(edges:list,source:int,sink:int,length_constraint:int):
    """Solve a constraint shortest path problem using MILP. Returns either a shortest path or False."""
    nodes = set([edge[0] for edge in edges]+[edge[1] for edge in edges])
    if source not in nodes or sink not in nodes:
        raise ValueError("Source or sink not in graph nodes.")
    else:
        # Create model
        m = gp.Model("constraint_shortest_path")

        # Add binary decision variables x[i,j] = 1 if edge (i,j) is used
        x = {}
        for i, j, f1, f2 in edges:
            x[i, j] = m.addVar(vtype=GRB.BINARY, name=f"x_{i}_{j}")
            x[j, i] = x[i, j]  # make symmetric

        # Flow conservation constraints
        for k in nodes:
            inflow = gp.quicksum(x[i, k] for i, j, *_ in edges if j == k)
            outflow = gp.quicksum(x[k, j] for i, j, *_ in edges if i == k)
            if k == source:
                m.addConstr(outflow - inflow == 1, f"flow_out_{k}")
            elif k == sink:
                m.addConstr(inflow - outflow == 1, f"flow_in_{k}")
            else:
                m.addConstr(inflow - outflow == 0, f"flow_balance_{k}")

        # Length constraint
        m.addConstr(gp.quicksum(edges[index][3]*x[edges[index][0], edges[index][1]] for index in range(len(edges))) <= length_constraint)

        # Objective: weighted sum of the two edge costs
        obj = gp.quicksum(edges[index][2]*x[edges[index][0], edges[index][1]] for index in range(len(edges)))
        m.setObjective(obj, GRB.MINIMIZE)

        # Optimize
        m.optimize()

        # Print results
        if m.status == GRB.OPTIMAL:
            result = []
            print(f"\nOptimal objective value: {m.objVal:.2f}")
            print("Selected edges:")
            for (i, j, f1, f2) in edges:
                if x[i, j].x > 0.5:
                    print(f"  ({i}, {j})  obj1={f1}, obj2={f2}")
                    result.append((i, j))
            return result
        else: return False

result = csp_mip(edges,1,12,8)
result = csp_mip(edges,1,12,10)
print(result)

# Add edges with attributes
for u, v, f1, f2 in edges:
    G.add_edge(u, v, obj1=f1, obj2=f2)

# Define a layout for visualization
pos = nx.spring_layout(G, seed=42, k=0.6)

# Draw the graph
plt.figure(figsize=(10,7))
nx.draw(
    G, pos,
    with_labels=True,
    node_color='lightblue',
    node_size=800,
    font_size=10,
    font_weight='bold',
    edge_color='gray'
)

# Create edge labels showing (obj1, obj2)
edge_labels = {(u, v): f"({d['obj1']},{d['obj2']})" for u, v, d in G.edges(data=True)}
nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='darkred', font_size=8)

nx.draw_networkx_edges(
    G, pos,
    edgelist=result,
    edge_color='red',
    width=3
)

plt.title("Graph with Two Objective Functions per Edge", fontsize=14)
plt.axis('off')
plt.tight_layout()
plt.show()