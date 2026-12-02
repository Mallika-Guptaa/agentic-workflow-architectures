{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypsa_add",
  "label": "pypsa.add",
  "doc": "Add named components and their attributes. abstract Operation; no executable adapter supplied",
  "inputs": {
    "network": {
      "type": "File",
      "doc": "Serialized PyPSA v1.4.0 network; transport contract, not an in-memory Python object.",
      "format": "https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF"
    },
    "class_name": {
      "type": {
        "type": "enum",
        "name": "ComponentClass",
        "symbols": [
          "Bus",
          "Line",
          "Generator",
          "Load"
        ]
      },
      "doc": ""
    },
    "name": {
      "type": "string",
      "doc": "One new unique component name."
    },
    "attributes": {
      "type": [
        {
          "name": "BusAttributes",
          "type": "record",
          "fields": [
            {
              "name": "component",
              "type": {
                "type": "enum",
                "name": "BusTag",
                "symbols": [
                  "Bus"
                ]
              },
              "doc": ""
            },
            {
              "name": "v_nom",
              "type": "double",
              "doc": ""
            }
          ]
        },
        {
          "name": "LineAttributes",
          "type": "record",
          "fields": [
            {
              "name": "component",
              "type": {
                "type": "enum",
                "name": "LineTag",
                "symbols": [
                  "Line"
                ]
              },
              "doc": ""
            },
            {
              "name": "bus0",
              "type": "string",
              "doc": ""
            },
            {
              "name": "bus1",
              "type": "string",
              "doc": ""
            },
            {
              "name": "r",
              "type": "double",
              "doc": ""
            },
            {
              "name": "x",
              "type": "double",
              "doc": ""
            },
            {
              "name": "s_nom",
              "type": "double",
              "doc": ""
            }
          ]
        },
        {
          "name": "GeneratorAttributes",
          "type": "record",
          "fields": [
            {
              "name": "component",
              "type": {
                "type": "enum",
                "name": "GeneratorTag",
                "symbols": [
                  "Generator"
                ]
              },
              "doc": ""
            },
            {
              "name": "bus",
              "type": "string",
              "doc": ""
            },
            {
              "name": "p_nom",
              "type": "double",
              "doc": ""
            },
            {
              "name": "p_set",
              "type": "double",
              "doc": ""
            },
            {
              "name": "q_set",
              "type": "double",
              "doc": ""
            },
            {
              "name": "control",
              "type": {
                "type": "enum",
                "name": "GeneratorControl",
                "symbols": [
                  "PQ",
                  "PV",
                  "Slack"
                ]
              },
              "doc": ""
            }
          ]
        },
        {
          "name": "LoadAttributes",
          "type": "record",
          "fields": [
            {
              "name": "component",
              "type": {
                "type": "enum",
                "name": "LoadTag",
                "symbols": [
                  "Load"
                ]
              },
              "doc": ""
            },
            {
              "name": "bus",
              "type": "string",
              "doc": ""
            },
            {
              "name": "p_set",
              "type": "double",
              "doc": ""
            },
            {
              "name": "q_set",
              "type": "double",
              "doc": ""
            }
          ]
        }
      ],
      "doc": "Discriminated single-component attribute record."
    },
    "suffix": {
      "type": "string",
      "doc": "",
      "default": ""
    },
    "overwrite": {
      "type": "boolean",
      "doc": "",
      "default": false
    },
    "return_names": {
      "type": "boolean",
      "doc": "",
      "default": true
    }
  },
  "outputs": {
    "network_out": {
      "type": "File",
      "doc": "Serialized PyPSA v1.4.0 network; transport contract, not an in-memory Python object.",
      "format": "https://example.org/power-function-catalog/v1#PyPSANetworkNetCDF"
    },
    "added_names": {
      "type": {
        "type": "array",
        "items": "string"
      },
      "doc": "Upstream returned index normalized to strings."
    }
  }
}
