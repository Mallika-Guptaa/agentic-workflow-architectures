{
  "cwlVersion": "v1.2",
  "class": "Operation",
  "id": "pypower_ext2int",
  "label": "pypower.ext2int",
  "doc": "Convert external case identifiers to internal contiguous indexing. abstract Operation; no executable adapter supplied",
  "inputs": {
    "ppc": {
      "type": "File",
      "doc": "PYPOWER v2 case JSON; preserve all columns and ordering metadata. See payload schema.",
      "format": "https://example.org/power-function-catalog/v1#PPC_external"
    }
  },
  "outputs": {
    "ppc_out": {
      "type": "File",
      "doc": "PYPOWER v2 case JSON; preserve all columns and ordering metadata. See payload schema.",
      "format": "https://example.org/power-function-catalog/v1#PPC_internal"
    }
  }
}
