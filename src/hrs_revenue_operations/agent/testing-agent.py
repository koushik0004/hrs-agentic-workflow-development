from hrs_revenue_operations.agent.graph import build_graph

g = build_graph()
out = g.invoke(
    {'user_query': 'Show my Stage 4 opportunities. Which are at risk and why?', 'user_id': 'user-alex', 'user_role': 'SalesManager', 'user_region': 'CE'},
    config={'configurable': {'thread_id': 'smoke-req-a'}}
)
print('INTENT:', out['intent'])
print('COST_LOG:', out['cost_log'])
print('SUMMARY:\n', out['final_response'])