"""Independent pre-test stage for the two cold WebView launches."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pdf_workspace import TEXT, SCAN, compact, import_pdf, reader, sha


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--fixture', choices=['text', 'scan'], default='text')
    for name in ('project', 'tool', 'binary', 'cache'):
        cli.add_argument('--' + name, type=Path, required=True)
    args = cli.parse_args()
    cache = args.cache.resolve()
    if cache.exists():
        raise SystemExit('PREP_CONFLICT: specify a fresh AV cache')
    start = time.perf_counter()
    with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
        folder = Path(tmp)
        with reader(args.binary.resolve(), folder) as (_, call):
            book, _ = import_pdf(call, SCAN if args.fixture == 'scan' else TEXT)
        catalog = json.loads((folder/'library/library.json').read_bytes())
        assert catalog['books'] == [book]
    env = dict(os.environ, AUTO_AV_CACHE_DIR=str(cache), AUTO_AV_LAZY='0',
               AUTO_UI_ENGINE='ace', AUTO_UI_BACK_TOPOLOGY='service', AUTO_AV_CACHE_DIAG='1')
    env.pop('AUTO_UI_AV_ROUTES_SHA256', None)
    subprocess.run([args.tool.resolve(), '--prepare-av-routes', 'src/front/app.at',
                    '/', '/book/' + book['book_id'] + '/chapter/0'],
                   cwd=args.project, env=env, check=True)
    ident = dict(routes=sha(cache/'av-routes-v1.json'), reader=sha(args.binary), tool=sha(args.tool))
    (cache/'reader-fixture.json').write_text(compact(dict(ident, catalog=catalog)), encoding='utf8')
    print('Preparation (s)', time.perf_counter()-start, ident)


if __name__ == '__main__':
    main()
