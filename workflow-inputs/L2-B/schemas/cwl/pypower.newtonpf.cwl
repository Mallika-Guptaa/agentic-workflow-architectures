{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_newtonpf",
  "label": "pypower.newtonpf",
  "doc": "Solve nonlinear AC equations using Newton iterations. abstract Operation; no executable adapter supplied",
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
    "Ybus": {
      "type": {
        "type": "array",
        "items": {
          "type": "array",
          "items": "https://example.org/power-function-catalog/v1#Complex"
        }
      },
      "doc": ""
    },
    "Sbus": {
      "type": {
        "type": "array",
        "items": "https://example.org/power-function-catalog/v1#Complex"
      },
      "doc": ""
    },
    "V0": {
      "type": {
        "type": "array",
        "items": "https://example.org/power-function-catalog/v1#Complex"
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
    },
    "ppopt": {
      "type": [
        "null",
        "File"
      ],
      "doc": "Whitelisted solver options, silent output; safe JSON only.",
      "default": null,
      "format": "https://example.org/power-function-catalog/v1#PYPOWEROptionsJSON"
    }
  },
  "outputs": {
    "V": {
      "type": {
        "type": "array",
        "items": "https://example.org/power-function-catalog/v1#Complex"
      },
      "doc": ""
    },
    "converged": {
      "type": "boolean",
      "doc": ""
    },
    "iterations": {
      "type": "int",
      "doc": ""
    }
  }
}
