import argparse
import hashlib
import json
import shutil
import subprocess
import tarfile
import time
import urllib.request
from pathlib import Path

RELEASE = '20261130-176-tools'
BASE = Path('/var/www/innovation-design')
NGINX_CONF = Path('/etc/nginx/snippets/inno-root.conf')
TOOLS_BLOCK = '''
location ^~ /tools/ {
    proxy_pass http://127.0.0.1:18607;
    limit_except GET HEAD { deny all; }
    proxy_set_header Host 127.0.0.1:18607;
    proxy_set_header Connection "";
    proxy_http_version 1.1;
    proxy_read_timeout 60s;
    proxy_buffering off;
    add_header X-Content-Type-Options "nosniff" always;
}
'''
UNIT = '''[Unit]
Description=GoodDesign app tools (read-only, loopback)
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/var/www/innovation-design/releases/20261130-176-tools
ExecStart=/var/www/innovation-design/venv/bin/python scripts/app_tools_server.py --port 18607
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
'''


def run(*args, check=True):
    return subprocess.run(args, check=check)


def fetch(path, contains=None):
    request = urllib.request.Request('http://127.0.0.1:18607' + path)
    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        assert response.status == 200, path
        if contains:
            assert contains.encode() in body, (path, contains)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', required=True, type=Path)
    args = parser.parse_args()
    stage = args.stage
    manifest = json.loads((stage / 'release-manifest.json').read_text())
    assert manifest['release'] == RELEASE
    for name, record in manifest['packages'].items():
        path = stage / name
        assert path.stat().st_size == record['bytes'], name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256'], name

    backup_root = Path('/var/lib/innovation-design/release-backups')
    backup = backup_root / RELEASE
    if backup.exists():
        shutil.rmtree(backup)
    backup.mkdir(parents=True, exist_ok=False)
    shutil_copy = NGINX_CONF.read_text()
    (backup / 'inno-root.conf.before').write_text(shutil_copy)

    current = (BASE / 'current').resolve()
    release_dir = BASE / 'releases' / RELEASE
    run('cp', '-a', str(current), str(release_dir))

    try:
        with tarfile.open(stage / 'tools-overlay.tar.gz') as archive:
            archive.extractall(release_dir, filter='data')

        Path('/etc/systemd/system/innovation-tools.service').write_text(UNIT)
        run('systemctl', 'daemon-reload')
        run('systemctl', 'enable', '--now', 'innovation-tools')

        text = NGINX_CONF.read_text()
        if 'location ^~ /tools/' not in text:
            NGINX_CONF.write_text(text.rstrip() + '\n' + TOOLS_BLOCK)
        run('nginx', '-t')
        run('systemctl', 'reload', 'nginx')

        # 等待索引构建完成后做健康检查
        for _ in range(60):
            try:
                fetch('/tools/api/stats', '"read_only": true')
                break
            except Exception:
                time.sleep(2)
        else:
            raise RuntimeError('tools 服务未就绪')
        fetch('/tools/', '好设计工具')
        fetch('/tools/assets/theme.css', '夜色')
        fetch('/tools/transfer/', '迁移类比搜索')
        with urllib.request.urlopen('http://127.0.0.1:18607/tools/api/search_stream?q=%E9%92%BB%E5%8F%96', timeout=60) as r:
            first = r.readline()
            assert b'"type"' in first
        result = {'release': RELEASE, 'service': 'innovation-tools', 'backup': str(backup)}
        (stage / 'activation-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except BaseException:
        run('systemctl', 'disable', '--now', 'innovation-tools', check=False)
        NGINX_CONF.write_text(shutil_copy)
        run('nginx', '-t', check=False)
        run('systemctl', 'reload', 'nginx', check=False)
        run('rm', '-rf', str(release_dir), check=False)
        raise


if __name__ == '__main__':
    main()
