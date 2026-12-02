# Sources and attribution

- OpenAI Responses function calling: https://developers.openai.com/api/docs/guides/function-calling — agent adapter uses response function calls and function-call outputs.
- OpenAI Python SDK: https://developers.openai.com/api/reference/python — environment-based client authentication.
- pandapower: https://github.com/e2nIEE/pandapower — installed version recorded in evidence/lock; trusted wrappers use network creation and DC flow; IEEE case9 smoke uses the shipped benchmark.
- SimBench: https://github.com/e2nIEE/simbench and https://simbench.de/ — installed network/profile benchmark, not observations. Consult upstream package/data licenses for redistribution.
- MetPy: https://github.com/Unidata/MetPy and https://unidata.github.io/MetPy/latest/tutorials/unit_tutorial.html — unit-aware quantities and conversion.
- xclim: https://github.com/Ouranosinc/xclim — `indices.tg_mean` on explicitly unit-tagged arrays.
- Open Power System Data. Time series, version 2020-10-06. https://doi.org/10.25832/time_series/2020-10-06 and https://data.open-power-system-data.org/time_series/2020-10-06/ — the fixture selects 2019 rows from that release, not a nonexistent release named “2019”. Consult source metadata for original-provider attribution and terms.
- NOAA NCEI GHCN-Daily: https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily and https://www.ncei.noaa.gov/pub/data/ghcn/daily/readme.txt — station daily observations, quality flags and tenths-of-degree encoding. Raw station subset URL is in the provenance file.
- NASA POWER methodology: https://power.larc.nasa.gov/docs/methodology/communities/ — meteorological parameters derive from MERRA-2; the saved API response retains returned source metadata and units. Not interchangeable with NOAA station observations.

Source retrieval times and exact URLs are recorded next to each downloaded subset. The local fixtures freeze those retrieved values even when upstream records are later revised. Only the saved subset hash is asserted to cover all saved bytes; an early-stopped stream hash is not the checksum of the complete upstream dataset.
