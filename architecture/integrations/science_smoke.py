"""Real libraries, benchmark inputs only. Separate from architecture P trial results."""
import importlib.metadata
import json
import math
from pathlib import Path
import hashlib

def main():
    import pandapower as pp
    import pandapower.networks as pn
    import simbench
    import metpy.calc as mpcalc
    from metpy.units import units
    import xarray as xr
    import pandas as pd
    net=pn.case9(); pp.runpp(net)
    assert net.converged and len(net.res_bus)==9
    assert abs(net.res_ext_grid.p_mw.sum()+net.res_gen.p_mw.sum()-net.res_load.p_mw.sum()-net.res_line.pl_mw.sum())<1e-5
    codes=simbench.collect_all_simbench_codes()
    assert len(codes)>0
    sb=simbench.get_simbench_net('1-LV-rural1--0-sw')
    profiles=simbench.get_absolute_values(sb,profiles_instead_of_study_cases=True)
    load_profiles=profiles[('load','p_mw')]
    assert len(load_profiles)>0 and load_profiles.shape[1]==len(sb.load)
    frozen=dict(provenance=dict(kind='synthetic_network_profile_benchmark',source='https://github.com/e2nIEE/simbench',package_version=importlib.metadata.version('simbench'),network='1-LV-rural1--0-sw',units='MW',year=None,selection='first 24 profile rows, all 13 load columns'),values=json.loads(load_profiles.iloc[:24].to_json(orient='split')))
    fixture=Path(__file__).resolve().parents[1]/'fixtures'/'simbench_profile_subset.json'
    if fixture.exists():
        assert json.loads(fixture.read_text())==frozen
    else:
        fixture.write_text(json.dumps(frozen,indent=2))
    pp.runpp(sb); assert sb.converged
    # Standard dry-air potential temperature at reference pressure equals temperature.
    theta=mpcalc.potential_temperature(1000*units.hPa,300*units.K).to('K').magnitude
    assert math.isclose(float(theta),300,abs_tol=1e-10)
    from xclim.indices import tg_mean
    tas=xr.DataArray([273.15,283.15,293.15],dims='time',coords={'time':pd.date_range('2019-01-01',periods=3)},attrs={'units':'K'})
    value=float(tg_mean(tas,freq='YS').values[0]); assert math.isclose(value,283.15,abs_tol=1e-8)
    report=dict(kind='library_smoke_only',versions={n:importlib.metadata.version(n) for n in ['pandapower','simbench','MetPy','xclim','openai']},
                ieee_case9_converged=True,simbench_code_count=len(codes),simbench_network='1-LV-rural1--0-sw',simbench_profile_shape=list(load_profiles.shape),simbench_converged=bool(sb.converged),simbench_fixture_sha256=hashlib.sha256(fixture.read_bytes()).hexdigest(),metpy_theta_K=float(theta),xclim_mean_K=value,
                observations_used=False,full_scientific_workflows_validated=False)
    print(json.dumps(report,indent=2))
if __name__=='__main__': main()
