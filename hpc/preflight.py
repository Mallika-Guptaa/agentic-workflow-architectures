"""Check storage, model cache and allocated GPU without exposing environment secrets."""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'architecture'))
from pilot.qwen_model import ModelStore

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--gpu',action='store_true')
    p.add_argument('--require-model',action='store_true')
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    cache=os.environ.get('HPC_MODEL_CACHE',str(ROOT/'runtime/models'))
    capacity=ModelStore(cache).check()
    errors=[]
    if not capacity['sufficient_disk']: errors.append('Insufficient model-cache disk space')
    if a.require_model and capacity['missing_files']: errors.append('Model cache is incomplete or failed hash verification; rerun preparation')
    versions={}
    for name in ('transformers','torch','accelerate','huggingface-hub','safetensors','jinja2','matplotlib'):
        try: versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name]='missing';errors.append('Missing dependency: '+name)
    hardware=[]
    if a.gpu:
        if not os.environ.get('SLURM_JOB_ID'):
            errors.append('GPU inference must run inside a Slurm allocation, not on the submit host')
        else:
            try:
                import torch
                if not torch.cuda.is_available(): errors.append('CUDA GPU unavailable; check allocation and driver compatibility')
                else:
                    for i in range(torch.cuda.device_count()):
                        props=torch.cuda.get_device_properties(i)
                        hardware.append(dict(index=i,name=props.name,memory_gib=round(props.total_memory/1024**3,2)))
                    if sum(x['memory_gib'] for x in hardware)<70:
                        errors.append('This unquantized preset requires at least 70 GiB total visible GPU memory; use the documented H200 allocation')
                    if not torch.cuda.is_bf16_supported(): errors.append('Allocated GPU does not support the BF16 preset')
            except Exception as e: errors.append('GPU inspection failed: '+type(e).__name__)
    result=dict(ok=not errors,errors=errors,python=platform.python_version(),system=platform.system(),
                machine=platform.machine(),slurm_job_id=os.environ.get('SLURM_JOB_ID'),
                versions=versions,gpus=hardware,model_cache=capacity,
                scope='existing analytical pilot; nine workflow bundles supplied separately, not executed')
    if a.output:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    return 0 if result['ok'] else 2

if __name__=='__main__':raise SystemExit(main())
