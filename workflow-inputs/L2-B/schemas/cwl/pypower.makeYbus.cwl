{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_makeYbus",
  "label": "pypower.makeYbus",
  "doc": "Build complex nodal and branch admittance matrices. abstract Operation; no executable adapter supplied",
  "requirements": [
    {
      "class": "SchemaDefRequirement",
      "types": [
        {
          "name": "https://example.org/power-function-catalog/v1#Complex",
          "type": "record",
          "fields": [
            {
              "name": "real",
              "type": "double"
            },
            {
              "name": "imag",
              "type": "double"
            }
          ],
          "doc": "Complex value encoded as real/imag, never a string."
        }
      ]
    }
  ],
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
    "Ybus": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "https://example.org/power-function-catalog/v1#Complex"
        }
      },
      "doc": "Sparse complex matrix expanded to complex-record dense transport."
    },
    "Yf": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "https://example.org/power-function-catalog/v1#Complex"
        }
      },
      "doc": "Sparse complex matrix expanded to complex-record dense transport."
    },
    "Yt": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "https://example.org/power-function-catalog/v1#Complex"
        }
      },
      "doc": "Sparse complex matrix expanded to complex-record dense transport."
    }
  }
}
