{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_makeSbus",
  "label": "pypower.makeSbus",
  "doc": "Build complex net bus power injection vector. abstract Operation; no executable adapter supplied",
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
    "Sbus": {
      "type": {
        "type": "array",
        "items": "https://example.org/power-function-catalog/v1#Complex"
      },
      "doc": ""
    }
  }
}
