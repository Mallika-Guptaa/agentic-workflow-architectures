{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_runpf",
  "label": "pypower.runpf",
  "doc": "Execute complete AC/DC power flow from a case. abstract Operation; no executable adapter supplied",
  "inputs": {
    "casedata": {
      "type": "File",
      "doc": "PYPOWER v2 case JSON; preserve all columns and ordering metadata. See payload schema.",
      "format": "https://example.org/power-function-catalog/v1#PPC_external"
    },
    "ppopt": {
      "type": [
        "null",
        "File"
      ],
      "doc": "Whitelisted solver options, silent output; safe JSON only.",
      "default": null,
      "format": "https://example.org/power-function-catalog/v1#PYPOWEROptionsJSON"
    },
    "fname": {
      "type": "string",
      "doc": "",
      "default": ""
    },
    "solvedcase": {
      "type": "string",
      "doc": "",
      "default": ""
    }
  },
  "outputs": {
    "results": {
      "type": "File",
      "doc": "PYPOWER v2 case JSON; preserve all columns and ordering metadata. See payload schema.",
      "format": "https://example.org/power-function-catalog/v1#PPC_solved_external"
    },
    "success": {
      "type": "boolean",
      "doc": ""
    }
  }
}
