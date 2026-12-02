{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypsa_set_snapshots",
  "label": "pypsa.set_snapshots",
  "doc": "Set snapshot index and reindex time-dependent tables. abstract Operation; no executable adapter supplied",
  "inputs": {
    "network": {
      "type": "File",
      "doc": "Serialized PyPSA v1.4.0 network; transport contract, not an in-memory Python object.",
      "format": "https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF"
    },
    "snapshots": {
      "type": {
        "type": "array",
        "items": "string"
      },
      "doc": "Unique ordered snapshot labels; ISO-8601 datetime strings for datetime mode."
    },
    "snapshot_kind": {
      "type": {
        "type": "enum",
        "name": "SnapshotKind",
        "symbols": [
          "labels",
          "datetime"
        ]
      },
      "doc": "Adapter-only conversion selector.",
      "default": "labels"
    },
    "default_snapshot_weightings": {
      "type": "double",
      "doc": "Positive base snapshot weighting; duration interpretation depends on the target weighting column.",
      "default": 1.0
    },
    "weightings_from_timedelta": {
      "type": "boolean",
      "doc": "Only valid with datetime snapshots.",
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
