{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_makeBdc",
  "label": "pypower.makeBdc",
  "doc": "Build DC susceptance matrices and phase-shift injections. abstract Operation; no executable adapter supplied",
  "inputs": {
    "baseMVA": {
      "type": "double",
      "doc": "Positive system power base."
    },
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
    "branch": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "double"
        }
      },
      "doc": "Branch matrix; idx_brch.py."
    }
  },
  "outputs": {
    "Bbus": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "double"
        }
      },
      "doc": ""
    },
    "Bf": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "double"
        }
      },
      "doc": ""
    },
    "Pbusinj": {
      "type": {
        "type": "array",
        "items": "double"
      },
      "doc": ""
    },
    "Pfinj": {
      "type": {
        "type": "array",
        "items": "double"
      },
      "doc": ""
    }
  }
}
