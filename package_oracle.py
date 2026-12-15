"""Build a portable ZIP without environments, private uploads, or caches."""
from pathlib import Path
import argparse,zipfile
ROOT=Path(__file__).resolve().parent
FILES=['app.py','runtime_config.py','portable_fonts.py','create_demo.py','smoke_test.py','test_portability.py','package_oracle.py','requirements.txt','requirements-oracle.txt','requirements-ocr.txt','README.md','PROJECT_PHASES.md','ORACLE_DEPLOY.md','BUILD_REPORT.md','DEMO.md','FAST_BUILD_RESOURCES.md']

def collect(include_models=True):
    paths=[ROOT/name for name in FILES]
    for directory in ['static','deploy','demo-screenshots','phase1']+(['models'] if include_models else []):
        for path in (ROOT/directory).rglob('*'):
            if not path.is_file():continue
            rel=path.relative_to(ROOT)
            if any(part.startswith('.') or part=='__pycache__' for part in rel.parts):continue
            if path.suffix in ('.pyc','.log') or path.name in ('server.env','source-api.json'):continue
            paths.append(path)
    for path in paths:
        if not path.is_file():raise SystemExit(f'Missing required deliverable: {path}')
    return sorted(set(paths))

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--ocr-only',action='store_true',help='Smaller bundle without model files; install/start with RESCUE_SEMANTIC=0')
    args=parser.parse_args();paths=collect(not args.ocr_only)
    output=ROOT/'oracel';output.mkdir(exist_ok=True)
    dest=output/('screenshot-rescue-oracle-ocr.zip' if args.ocr_only else 'screenshot-rescue-oracle.zip')
    with zipfile.ZipFile(dest,'w',allowZip64=True) as archive:
        for path in paths:
            archive.write(path,path.relative_to(ROOT).as_posix(),compress_type=zipfile.ZIP_STORED if path.suffix in ('.safetensors','.onnx','.png','.jpg','.model') else zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as archive:
        names=archive.namelist()
        assert len(names)==len(paths)
        assert not any(n.startswith(('.venv','data/','.cache/')) or n.endswith('server.env') for n in names)
        bad=archive.testzip()
        if bad:raise SystemExit('Archive CRC verification failed: '+bad)
    print(f'Created and CRC-verified {dest}\nFiles: {len(paths)}; bytes: {dest.stat().st_size}; private data/environment/cache excluded')
if __name__=='__main__':main()
