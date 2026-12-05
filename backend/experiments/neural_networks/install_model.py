"""Install the frozen model locally, verifying its recorded SHA-256; no training."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    selection = json.loads((ROOT / 'results/phase3/evaluation.json').read_text(encoding='utf-8'))['selected_checkpoint']
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != selection['sha256']:
        parser.error('SHA-256 differs from the frozen Phase 3 checkpoint')
    target = ROOT.parents[1] / 'artifacts/ml/phase3-selected/model.pt'
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != selection['sha256']:
        parser.error('Refusing to overwrite a different local model')
    target.parent.mkdir(parents=True, exist_ok=True)
    if args.source.resolve() != target.resolve():
        shutil.copyfile(args.source, target)
    print(f'Installed {target} ({target.stat().st_size} bytes), SHA-256 {selection["sha256"]}')


if __name__ == '__main__':
    main()
