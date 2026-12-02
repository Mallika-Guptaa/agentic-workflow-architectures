{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_dcpf",
  "label": "pypower.dcpf",
  "doc": "Solve bus angles from DC matrix and injection vector. abstract Operation; no executable adapter supplied",
  "inputs": {
    "B": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "double"
        }
      },
      "doc": ""
    },
    "Pbus": {
      "type": {
        "type": "array",
        "items": "double"
      },
      "doc": "Net active injection corrected for phase-shift/shunt conventions before calling."
    },
    "Va0": {
      "type": {
        "type": "array",
        "items": "double"
      },
      "doc": ""
    },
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
  },
  "outputs": {
    "Va": {
      "type": {
        "type": "array",
        "items": "double"
      },
      "doc": ""
    }
  }
}
