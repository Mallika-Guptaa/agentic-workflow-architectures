# Datasets for L3-A

## What is included

- `case30` and `case118`: published PYPOWER benchmark network models from the pinned official repository, not measured German grid states. Downloaded source bytes were verified against the preserved official source.
- `inputs.case30.json` / `inputs.case118.json`: ready native input manifests for this workflow. File paths are relative to the workflow folder. File.path is used because the directory name contains a space. Use either manifest in place of the starter inputs.json when submitting inputs; no workflow code or connections change.
- `demand_2019.csv`: 8,760 hourly reported German demand records in MW, selected from the official OPSD release 2020-10-06. Original values retained; no missing demand, interpolation or imputation.
- `load_allocation.csv`: derived benchmark-bus load allocation, retaining original signed PD/QD and their original spatial proportions. This is a model transformation, not measured bus-level demand.
- Native case JSON or PyPSA NetCDF inputs: prepared for **2019-01-01T00:00:00Z** using multiplier **0.743069022125366**. No scientific function code was modified. Before calling PYPOWER, the normal JSON input decoder must convert every present numerical table (bus, gen, branch, gencost and areas) to NumPy arrays; this is input serialization, not a workflow change.

## Preparation

Reference demand is the mean of the first 168 UTC hours of January 2019: **55932.8928571429 MW**. Multiplier(t) = reported demand(t)/reference. PD and QD are multiplied by it; scheduled generator PG is scaled by the same multiplier as a declared benchmark dispatch assumption. Voltage setpoints and topology are retained. Actual reactive-demand and bus-dispatch observations are not provided by OPSD.

The saved native inputs are ready for the first timestamp. The remaining 2019 CSV rows are also included, but have **not** all been materialized or simulated. To analyze a different hour, an input-preparation layer applies the same documented mapping to the case and supplies another native input; the workflow structure need not change. No claim that the full year has run.

## Limits

`branch_limits.csv` preserves original RATE_A in **MVA** and separately labels the experimental DC active-flow proxy **0.95 × RATE_A in MW**. This is an explicit assumed policy, not a physical unit conversion or observed thermal limit. Zero ratings are treated as unconstrained and omitted from flow_limits; large placeholder ratings are flagged. In particular, case118 ratings are not being claimed as real operational limits. Settings inherit the existing bounded reduction policy; immediate acceptance or bounded failure is possible. These data do not certify AC thermal/security feasibility.

## Verification and classification

Official downloads and source hashes checked. CSV timestamps/counts, array shapes, references, native payloads and local file paths checked. Prepared initial snapshots pass numerical PYPOWER AC/DC and PyPSA linear-flow preflights; this is not an OPF/dispatch-limit feasibility certificate. Source data, modeled assumptions and scenario settings are deliberately distinguished. No hidden expected solution, new workflow implementation or test oracle is included here.

## Sources and attribution

- case30.py: https://raw.githubusercontent.com/rwl/PYPOWER/c7f1cf50bedd34012b92fae4f092ec55617546a8/pypower/case30.py
  SHA-256: `f7f8c565be22f30d4ba9facab8707072ef5dc3bacb6ea9ef57245c11e0bde9f6`; retrieved 2026-11-19T06:44:43.051689+00:00.
- case118.py: https://raw.githubusercontent.com/rwl/PYPOWER/c7f1cf50bedd34012b92fae4f092ec55617546a8/pypower/case118.py
  SHA-256: `90c28f0d55324a6f11b6371c3fd8424b3c1bc18830699deaec207d7d72e50c25`; retrieved 2026-11-19T06:44:43.189749+00:00.
- datapackage.json: https://data.open-power-system-data.org/time_series/2020-10-06/datapackage.json
  SHA-256: `2f4b7ae48e1352deb1991728e013fe42e742af5e81a5140d87185e470cd0ac36`; retrieved 2026-11-19T06:44:44.399078+00:00.
- opsd-hourly.csv: https://data.open-power-system-data.org/time_series/2020-10-06/time_series_60min_singleindex.csv
  SHA-256: `6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8`; retrieved 2026-11-19T06:44:54.002329+00:00.

OPSD attribution: Open Power System Data (2020), Data Package Time series, version 2020-10-06, https://doi.org/10.25832/time_series/2020-10-06. Selected field describes reported German total load and cites ENTSO-E Transparency/OPSD processing. Retain underlying source terms: https://data.open-power-system-data.org/time_series/2020-10-06/ . PYPOWER original BSD-style copyright/license notices are already preserved under this workflow's upstream source folder (or the pinned source repository for a PyPSA-only workflow); retain them when redistributing derived network data.

## Saved-file checksums


Original PYPOWER license retained for the derived network data:

```text
Copyright (c) 1996-2015, Power System Engineering Research Center (PSERC)
and individual contributors (see AUTHORS file for details).
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:

1. Redistributions of source code must retain the above copyright
notice, this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright
notice, this list of conditions and the following disclaimer in the
documentation and/or other materials provided with the distribution.

3. Neither the name of the copyright holder nor the names of its
contributors may be used to endorse or promote products derived from
this software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS
IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED
TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A
PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
HOLDER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED
TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF
LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING
NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.


```

- `branch_limits.csv`: `6a8b97d10aaee278513d658a8098b3612e3e2640ebea2502ae840c07ac6e6e58`
- `case118.json`: `0fad8464e4278a669c168eadb0827ddd1891e7c4e163f549c18d8942245e8727`
- `case30.json`: `3237c1f497b09936855300a0cd459007513ca9203e02f6a9ff157d44181b5a69`
- `demand_2019.csv`: `961d1b24321a92d32fda7faf4efd561051a9fc36a1c67739d2f83ebe1682b985`
- `inputs.case118.json`: `76a373b50f7219aa95814f3757e52e336610220ae4ff5e7411dd18993dfa30db`
- `inputs.case30.json`: `9f94c44c12094960e14548a8699157d1caf37680afb942851acc1b867dfd3f92`
- `load_allocation.csv`: `7ece323d39a2a5eb94501bc71a2a1e4faa7643ce60545227817a41468d167a87`
