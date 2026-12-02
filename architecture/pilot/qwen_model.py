"""Pinned, verified official weights. No remote Python or pickle model loading."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

LOCK_PATH = Path(__file__).parent / 'models' / 'qwen.lock.json'

class ModelStore:
    def __init__(self, cache='.models', lock=None):
        self.lock = lock or json.loads(LOCK_PATH.read_text())
        self.folder = Path(cache).expanduser().resolve() / self.lock['revision']
        for f in self.lock['files']:
            if Path(f['path']).is_absolute() or '..' in Path(f['path']).parts:
                raise ValueError('unsafe model filename')

    def valid(self, f):
        path = self.folder / f['path']
        if path.is_symlink() or not path.is_file() or path.stat().st_size != f['size']:
            return False
        h = hashlib.sha256() if f['algorithm'] == 'sha256' else hashlib.sha1()
        if f['algorithm'] == 'git-blob-sha1':
            h.update(('blob ' + str(f['size']) + '\0').encode())
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b''):
                h.update(chunk)
        return h.hexdigest() == f['digest']

    def check(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        missing = [f for f in self.lock['files'] if not self.valid(f)]
        needed = sum(f['size'] for f in missing)
        free = shutil.disk_usage(self.folder).free
        # Allow download temporary files/metadata. Model RAM/VRAM is a separate requirement.
        required = needed + (2 * 1024**3 if needed else 0)
        return dict(model=self.lock['model_id'], revision=self.lock['revision'],
                    total_bytes=sum(f['size'] for f in self.lock['files']),
                    missing_files=[f['path'] for f in missing], download_bytes=needed,
                    required_free_bytes=required, available_bytes=free,
                    sufficient_disk=free >= required, cache=str(self.folder))

    def ensure(self, downloader=None):
        status = self.check()
        if not status['missing_files']:
            return self.folder
        if not status['sufficient_disk']:
            raise RuntimeError('Insufficient model-cache disk space: need %.1f GB free, have %.1f GB. Use --model-cache on a larger disk.' %
                               (status['required_free_bytes']/1e9, status['available_bytes']/1e9))
        if downloader is None:
            from huggingface_hub import snapshot_download
            downloader = snapshot_download
        try:
            downloader(repo_id=self.lock['model_id'], revision=self.lock['revision'],
                       local_dir=str(self.folder), allow_patterns=status['missing_files'], token=False, force_download=True)
        except Exception:
            raise RuntimeError('Official model download failed; no alternate model was used') from None
        if not all(self.valid(f) for f in self.lock['files']):
            raise RuntimeError('Model file hash verification failed; inference blocked')
        return self.folder

class LocalGenerator:
    def __init__(self, cache='.models', device='auto', dtype='bfloat16', max_new_tokens=4096, max_input_tokens=16384):
        if device not in ('auto', 'cpu', 'cuda', 'mps') or dtype not in ('bfloat16', 'float16', 'float32'):
            raise ValueError('unsupported device or dtype')
        if not 1 <= max_new_tokens <= 8192 or not 1 <= max_input_tokens <= 32768:
            raise ValueError('token limits exceeded')
        self.store = ModelStore(cache)
        self.device, self.dtype = device, dtype
        self.max_new_tokens, self.max_input_tokens = max_new_tokens, max_input_tokens
        self.model = self.tokenizer = None
        self.identity = dict(provider='local-transformers', model=self.store.lock['model_id'],
            revision=self.store.lock['revision'],
            file_manifest_sha256=hashlib.sha256(json.dumps(self.store.lock, sort_keys=True).encode()).hexdigest(),
            device=device, dtype=dtype,
            max_new_tokens=max_new_tokens, max_input_tokens=max_input_tokens,
            do_sample=False, enable_thinking=False)

    def __call__(self, messages, tools=None):
        # Disk check precedes heavy imports; the weights are downloaded only once.
        if self.model is None:
            folder = self.store.ensure()
            import torch
            from transformers import AutoTokenizer, AutoModelForImageTextToText
            self.tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True, trust_remote_code=False)
            self.model = AutoModelForImageTextToText.from_pretrained(folder,
                local_files_only=True, trust_remote_code=False, use_safetensors=True,
                dtype=getattr(torch, self.dtype), device_map=self.device)
            self.model.eval()
        import torch
        prompt = self.tokenizer.apply_chat_template(messages, tools=tools or None,
                    tokenize=False, add_generation_prompt=True, enable_thinking=False)
        inputs = self.tokenizer(prompt, return_tensors='pt', add_special_tokens=False)
        count = inputs['input_ids'].shape[-1]
        if count > self.max_input_tokens:
            raise RuntimeError('Qwen input token budget exceeded; context was not silently truncated')
        inputs = inputs.to(self.model.device)
        with torch.inference_mode():
            result = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens, do_sample=False)
        generated = result[0, count:]
        if len(generated) >= self.max_new_tokens:
            raise RuntimeError('Qwen output token budget exhausted; truncated edit rejected')
        return dict(text=self.tokenizer.decode(generated, skip_special_tokens=False),
                    input_tokens=count, output_tokens=len(generated))

def main():
    p = argparse.ArgumentParser(description='Check or download pinned Qwen3.8-27B weights')
    p.add_argument('--cache', default='.models')
    p.add_argument('--download', action='store_true')
    a = p.parse_args()
    store = ModelStore(a.cache)
    if a.download:
        store.ensure()
    result = store.check()
    print(json.dumps(result, indent=2))
    return 0 if result['sufficient_disk'] else 2

if __name__ == '__main__':
    raise SystemExit(main())
