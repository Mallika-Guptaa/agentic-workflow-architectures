{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypsa_determine_network_topology",
  "label": "pypsa.determine_network_topology",
  "doc": "Determine connected electrical subnetworks. abstract Operation; no executable adapter supplied",
  "inputs": {
    "network": {
      "type": "File",
      "doc": "Serialized PyPSA v1.4.0 network; transport contract, not an in-memory Python object.",
      "format": "https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF"
    },
    "investment_period": {
      "type": [
        "null",
        "int"
      ],
      "doc": "Investment period; narrowed to integer or null.",
      "default": null
    },
    "skip_isolated_buses": {
      "type": "boolean",
      "doc": "",
      "default": false
    },
    "cycle_basis_method": {
      "type": {
        "type": "enum",
        "name": "CycleMethod",
        "symbols": [
          "bfs-refined",
          "paton"
        ]
      },
      "doc": "",
      "default": "bfs-refined"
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
