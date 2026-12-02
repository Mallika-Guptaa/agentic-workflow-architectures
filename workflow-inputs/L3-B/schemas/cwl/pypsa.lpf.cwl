{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypsa_lpf",
  "label": "pypsa.lpf",
  "doc": "Execute linear power flow over selected snapshots. abstract Operation; no executable adapter supplied",
  "inputs": {
    "network": {
      "type": "File",
      "doc": "Serialized PyPSA v1.4.0 network; transport contract, not an in-memory Python object.",
      "format": "https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF"
    },
    "snapshots": {
      "type": [
        "null",
        {
          "type": "array",
          "items": "string"
        }
      ],
      "doc": "Selected existing labels; null means all.",
      "default": null
    },
    "skip_pre": {
      "type": "boolean",
      "doc": "Force upstream preprocessing.",
      "default": false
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
