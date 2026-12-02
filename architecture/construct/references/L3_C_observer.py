def observe(outputs, inputs):
    c = outputs['comparison']
    return dict(angle=float(c['max_bus_angle_difference_rad']),
                flow=float(c['max_branch_active_flow_difference_MW']),
                within=bool(c['within_tolerance']))
