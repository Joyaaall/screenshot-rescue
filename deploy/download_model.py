"""Download the pinned, locally tested model directly on the server."""
import argparse,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
REPO='google/embeddinggemma-2'
REVISION='f9972ac22e696a105c482202646979e33e4b5a1e'
PATTERNS=['*.json','*.safetensors','tokenizer.model','*.jinja','README.md','LICENSE*']

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run',action='store_true',help='Check model files and sizes without downloading weights')
    args=parser.parse_args()
    os.environ['HF_HOME']=str(ROOT/'.cache/huggingface')
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    os.environ.pop('HF_HUB_OFFLINE',None)
    from huggingface_hub import snapshot_download
    result=snapshot_download(repo_id=REPO,revision=REVISION,local_dir=str(ROOT/'models/embeddinggemma-2'),allow_patterns=PATTERNS,max_workers=2,dry_run=args.dry_run)
    if args.dry_run:
        print('Pinned revision:',REVISION)
        print('Files:',len(result))
        print('Bytes requiring download:',sum(x.file_size for x in result if x.will_download))
        for entry in result:print(entry.filename,entry.file_size,'download' if entry.will_download else 'cached')
    else:
        folder=Path(result)
        for filename in ('config.json','tokenizer_config.json','modules.json','model.safetensors'):
            if not (folder/filename).is_file():raise SystemExit('Missing model file: '+filename)
        print('Model downloaded to',folder,'at revision',REVISION)
        print('Startup/inference readiness must still be checked in /api/status.')
if __name__=='__main__':main()
