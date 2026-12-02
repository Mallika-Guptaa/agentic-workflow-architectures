# Datasets for L1-A

## What is included

- `case30` and `case118`: published PYPOWER benchmark network models from the pinned official repository, not measured German grid states. Downloaded source bytes were verified against the preserved official source.
- `inputs.case30.json` / `inputs.case118.json`: ready native input manifests for this workflow. File paths are relative to the workflow folder. File.path is used because the directory name contains a space. Use either manifest in place of the starter inputs.json when submitting inputs; no workflow code or connections change.
- `buses.csv` and `branches.csv`: exact source numeric columns for both benchmark networks. Each case JSON preserves the complete original case, including generation/cost fields not required by makeYbus. The JSON input decoder must convert numerical tables bus/gen/branch/gencost/areas, where present, to NumPy arrays before ext2int. Demand profiles are omitted because Ybus depends on topology/electrical parameters, not load variation.

## Verification and classification

Official downloads and source hashes checked. CSV timestamps/counts, array shapes, references, native payloads and local file paths checked. Prepared initial snapshots pass numerical PYPOWER AC/DC and PyPSA linear-flow preflights; this is not an OPF/dispatch-limit feasibility certificate. Source data, modeled assumptions and scenario settings are deliberately distinguished. No hidden expected solution, new workflow implementation or test oracle is included here.

## Sources and attribution

- case30.py: https://raw.githubusercontent.com/rwl/PYPOWER/c7f1cf50bedd34012b92fae4f092ec55617546a8/pypower/case30.py
  SHA-256: `f7f8c565be22f30d4ba9facab8707072ef5dc3bacb6ea9ef57245c11e0bde9f6`; retrieved 2026-11-19T06:44:43.051689+00:00.
- case118.py: https://raw.githubusercontent.com/rwl/PYPOWER/c7f1cf50bedd34012b92fae4f092ec55617546a8/pypower/case118.py
  SHA-256: `90c28f0d55324a6f11b6371c3fd8424b3c1bc18830699deaec207d7d72e50c25`; retrieved 2026-11-19T06:44:43.189749+00:00.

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

- `branches.csv`: `358f302db1dcaa1754c1b0a707fd2a026cc79a3ec21de387d8cd162ae136137e`
- `buses.csv`: `ef06270064f35722b6e9cfead664cc717db3ffc71fb72a4f20bbd0ddd211bd1b`
- `case118.json`: `e02c9e5596a0899510d65f42d2ff56787d95283afe00eba41efcb8495bf88d97`
- `case30.json`: `779bcdf95126360acd002ca187f644b4b39d857672749cde42bb8ddcd04b207e`
- `inputs.case118.json`: `0d076df968796179683b90cefc220c36d732008bd7c05522b91fa4171318f3e3`
- `inputs.case30.json`: `251163136d3804314885a56bf73c7d72f58fccb6bc42a254c0d743363064a6bb`
