"""Trusted adapters for installed libraries. Upstream scientific functions remain untouched.
Only use with explicitly selected backend; imports are never controlled by candidate code.
"""
def kelvin(values):
    from metpy.units import units
    return (units.Quantity(values,'degC').to('K').magnitude).tolist()

def mean_temperature(values):
    import pandas as pd
    import xarray as xr
    from xclim.indices import tg_mean
    array=xr.DataArray(values,dims='time',coords={'time':pd.date_range('2019-01-01',periods=len(values))},attrs={'units':'K'})
    return float(tg_mean(array,freq='YS').values[0])

def dc_flow(values):
    import math
    import pandapower as pp
    net=pp.create_empty_network(sn_mva=1)
    buses=[pp.create_bus(net,vn_kv=110) for _ in range(3)]
    pp.create_ext_grid(net,buses[0])
    for a,b in [(0,1),(0,2),(1,2)]:
        pp.create_impedance(net,buses[a],buses[b],rft_pu=0,xft_pu=.1,sn_mva=1)
    for bus,p in zip(buses[1:],values): pp.create_load(net,bus,p_mw=p,q_mvar=0)
    pp.rundcpp(net)
    if not net.converged: raise ValueError('DC power flow did not converge')
    return [math.radians(float(net.res_bus.at[b,'va_degree'])) for b in buses[1:]]

def functions():
    return {'to_kelvin':kelvin,'mean_temperature':mean_temperature,'dc_flow':dc_flow}
