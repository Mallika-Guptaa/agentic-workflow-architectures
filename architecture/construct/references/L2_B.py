"""Private Test 3 for L2-B."""
CHECKS = ('reference_voltages', 'independent_power_balance', 'voltage_setpoints_and_reference')


def checks(obs, ref, canonical):
    out = {c: False for c in CHECKS}
    if not obs or 'observer_error' in obs or 'max_p_mismatch' not in obs:
        return out
    a, b = obs['V'], ref['V']
    out['reference_voltages'] = len(a[0]) == len(b[0]) and all(
        abs(x - y) <= 1e-7 for x, y in zip(a[0] + a[1], b[0] + b[1]))
    out['independent_power_balance'] = obs['max_p_mismatch'] < 1e-6 and obs['max_q_mismatch'] < 1e-6
    out['voltage_setpoints_and_reference'] = obs['setpoint_error'] < 1e-8 and obs['slack_angle_error'] < 1e-8
    return out
