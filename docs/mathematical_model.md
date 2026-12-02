# Mathematical Optimization Model

## 1. Problem Definition

The objective is to find a minimum-cost vehicle evacuation
route on a directed road network under simulated disaster
conditions.

The model considers road length, synthetic hazard intensity,
and road availability.

The current implementation is an academic simulation and
must not be used for real emergency navigation.

## 2. Road Network

The road network is represented by a directed multigraph:

G = (V, E)

Each edge is identified by:

e = (u, v, k)

Where:
- u: Origin node
- v: Destination node
- k: Parallel edge identifier

Current road network:
- City: Kirsehir
- Nodes: 784
- Directed edges: 2134
- Largest strongly connected component: 770 nodes

## 3. Optimization Classification

- Binary Integer Linear Programming formulation
- Constrained optimization
- Multivariable optimization
- Minimization problem
- Dynamic parameters across simulation time steps

Each optimization problem is solved using a fixed snapshot
of edge costs and availability.

## 4. Decision Variables

x_e = 1 if edge e is selected.
x_e = 0 otherwise.

For the current network, the binary formulation contains
2134 edge decision variables.

## 5. Model Parameters

d_e       : Edge length in meters
r_e(t)    : Synthetic hazard intensity in [0, 1]
a_e(t)    : Edge availability in {0, 1}
alpha     : Distance weight
beta      : Risk weight
D_ref     : Reference distance
r_max     : Maximum permitted edge risk

Default experimental configuration:

alpha = 0.4
beta = 0.6
D_ref = 100 meters
r_max = 0.8

alpha + beta = 1

## 6. Normalization

Normalized distance:

distance_cost = d_e / D_ref

Normalized spatial hazard exposure:

risk_cost = r_e(t) * d_e / D_ref

The reference distance remains constant across experiments.

Hazard exposure is a synthetic spatial cost, not a
probability of injury or real-world damage.

## 7. Objective Function

Minimize:

Z(t) = SUM[c_e(t) * x_e]

Where:

c_e(t) = alpha * distance_cost
         + beta * risk_cost

Equivalent formulation:

c_e(t) = (d_e / D_ref) *
         (alpha + beta * r_e(t))

## 8. Constraints

### 8.1 Flow Conservation

For each node v:

SUM(outgoing selected edges)
- SUM(incoming selected edges)

=  1 at the source
= -1 at the destination
=  0 at intermediate nodes

### 8.2 Road Availability

x_e <= a_e(t)

Closed edges cannot be selected.

### 8.3 Hazard Threshold

If r_e(t) > r_max, then x_e = 0.

### 8.4 Binary Decision Variables

x_e belongs to {0, 1}.

### 8.5 Road Direction

Only existing directed edges may be selected.

## 9. Solution Approach

At each simulation snapshot, the feasible road network is
constructed by excluding unavailable and prohibited edges.

The resulting nonnegative weighted shortest-path problem
can be solved using Dijkstra and A*.

For risk-only configurations, zero-cost edges are possible.
Route reconstruction must avoid unnecessary cycles.

The binary linear formulation defines the mathematical
problem. An independent ILP solver has not yet been used.

## 10. Baseline Configuration

The baseline assumes:

- All edges available
- All synthetic hazard intensities equal to zero

These assumptions do not describe verified real-world
road conditions.

## 11. Validation Results

Road network:
- Nodes: 784
- Edges: 2134
- Invalid edge lengths: 0

Baseline cost integration:
- Feasible edges: 2134
- Infeasible edges: 0
- Invalid edge costs: 0
- Minimum edge cost: 0.007613492172422566
- Maximum edge cost: 1.2785707266167747
- Mean edge cost: 0.2894804632614055
- Total network edge cost: 617.7513085998374

Automated tests:
- Environment: 12 passed
- Road network: 13 passed
- Optimization model: 44 passed
- Graph cost integration: 22 passed
- Total: 91 passed

The sum of all network edge costs is not the optimal
objective value of a source-to-destination route.

## 12. Limitations

- Single-vehicle routing
- Synthetic disaster hazards
- No live traffic information
- No verified physical disaster propagation model
- No real emergency evacuation guidance

The proposed dynamic replanning policy will be evaluated
experimentally in later development stages.

## 13. Implementation Modules

- src/map_loader.py
- src/graph_utils.py
- src/optimization_model.py
- src/graph_costs.py
- src/visualization.py

## 14. Data Source

OpenStreetMap contributors

https://www.openstreetmap.org/copyright
