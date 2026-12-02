{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypsa_import_from_pypower_ppc",
  "label": "pypsa.import_from_pypower_ppc",
  "doc": "Import a version-2 PYPOWER case into a PyPSA network. abstract Operation; no executable adapter supplied",
  "inputs": {
    "network": {
      "type": "File",
      "doc": "Serialized PyPSA v1.4.0 network; transport contract, not an in-memory Python object.",
      "format": "https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF"
    },
    "ppc": {
      "type": "File",
      "doc": "PYPOWER v2 case JSON; preserve all columns and ordering metadata. See payload schema.",
      "format": "https://example.org/power-function-catalog/v1#PPC_external"
    },
    "overwrite_zero_s_nom": {
      "type": [
        "null",
        "double"
      ],
      "doc": "Optional positive replacement rating in MVA.",
      "default": null
    }
  },
  "outputs": {
    "network_out": {
      "type": "File",
      "doc": "Serialized PyPSA v1.4.0 network; transport contract, not an in-memory Python object.",
      "format": "https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF"
    }
  }
}
