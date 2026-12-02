{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_bustypes",
  "label": "pypower.bustypes",
  "doc": "Identify reference, PV and PQ bus index sets. abstract Operation; no executable adapter supplied",
  "inputs": {
    "bus": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "double"
        }
      },
      "doc": "Bus matrix; columns defined by original idx_bus.py."
    },
    "gen": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "double"
        }
      },
      "doc": "Generator matrix; idx_gen.py."
    }
  },
  "outputs": {
    "ref": {
      "type": {
        "type": "array",
        "items": "int"
      },
      "doc": ""
    },
    "pv": {
      "type": {
        "type": "array",
        "items": "int"
      },
      "doc": ""
    },
    "pq": {
      "type": {
        "type": "array",
        "items": "int"
      },
      "doc": ""
    }
  }
}
