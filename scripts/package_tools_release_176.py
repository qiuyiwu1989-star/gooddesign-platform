import hashlib
import json
import shutil
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RELEASE = '20261130-176-tools'
OUT = ROOT / 'output/deploy-176'
FILES = [
    'scripts/app_tools_server.py',
    'extensions/app-tools/theme.css',
    'extensions/app-tools/common.js',
    'original-app/public/awards.json',
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    tar_path = OUT / 'tools-overlay.tar.gz'
    with tarfile.open(tar_path, 'w:gz') as archive:
        for name in FILES:
            archive.add(ROOT / name, arcname=name)
    manifest = {
        'release': RELEASE,
        'scope': 'runtime overlay: app tools service only',
        'files': FILES,
        'packages': {tar_path.name: {'bytes': tar_path.stat().st_size, 'sha256': sha(tar_path)}},
    }
    (OUT / 'release-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
