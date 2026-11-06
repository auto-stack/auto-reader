"""Deterministic 1000-book isolated library and independent whole-library oracle.

Fixture construction is not an import performance test. Originals and metadata
are real files; tests must additionally load this library through the product.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import uuid


def text_fingerprint(text):
    def fold(value, term):
        value = ((value * 131 + term + 1 + 2**31) % 2**32) - 2**31
        return value % 1000000007 if value >= 0 else -((-value) % 1000000007)
    value = 17
    for line in text.split('\n'):
        value = fold(value, len(line.encode('utf-8')))
        for char in line[:64]:
            value = fold(value, ord(char))
    size = len(text.encode('utf-8'))
    return f'ph1:{size}:{fold(value, size % 1000000007)}'


def json_file(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')),
                    encoding='utf-8')


def generate(out):
    out = Path(out).resolve()
    out.mkdir(exist_ok=False, parents=True)
    data = out / 'data'
    data.mkdir()
    books, entries, oracle = [], [], []
    prefixes = ['中文 书', 'Book ', '同名书', '同行笔记', '自然序卷']
    for i in range(1000):
        bid = str(uuid.uuid5(uuid.NAMESPACE_URL, f'autoreader:009:fixture:{i}'))
        title = prefixes[i % 5] + str((i // 5) % 37)
        if i % 31 == 0:
            title = '同名书2'
        author = ['张三', 'Ada', '李四', '同名作者'][i % 4]
        fmt = 'txt' if i % 2 == 0 else 'md'
        text = f'Fixture book {i:04d}.\nA complete, distinct, managed original.\n'
        blob = text.encode()
        source_hash = text_fingerprint(text)
        managed = data / 'books' / source_hash.replace(':', '-') / f'original.{fmt}'
        managed.parent.mkdir(parents=True)
        managed.write_bytes(blob)
        meta = dict(version=1, source_sha256=source_hash, total_chapters=1,
                    total_words=len(text.strip().encode()), chapters=[
                        dict(number=1, title=title, body_off=0, body_len=len(blob),
                             word_count=len(text.strip().encode()))])
        json_file(data / f'{bid}.meta.json', meta)
        record = dict(book_id=bid, source_hash=source_hash, title=title,
                      author=author, format=fmt, original_path=f'fixture:{i}/{title}.{fmt}',
                      managed_path=managed.as_posix(), size=len(blob), chapter_count=1,
                      import_version=1, created_at=1700000000 + i)
        books.append(record)
        tags = ['研究'] if i % 7 == 0 else []
        if i % 11 == 0:
            tags.append('tag2')
        groups = ['group-a'] if i % 3 == 0 else []
        if i % 13 == 0:
            groups.append('group-b')
        entry = dict(book_id=bid, cover='', cover_source='', title_override='',
                     author_override='', tags=tags, group_ids=groups,
                     status=['unread', 'reading', 'finished'][i % 3],
                     last_opened_at=1700100000 + (i % 17), added_order=1000-i)
        entries.append(entry)
        oracle.append(dict(record, **{k: entry[k] for k in
                                     ['tags', 'group_ids', 'status', 'last_opened_at', 'added_order']},
                           sha256=hashlib.sha256(blob).hexdigest(), body=text.strip()))
    json_file(data / 'library.json', dict(version=1, books=books))
    json_file(data / 'library-catalog.json', dict(version=1,
        groups=[dict(group_id=g, name=n, created_at=1700000000) for g, n in
                [('group-a', '甲组'), ('group-b', '乙组')]], books=entries,
        prefs=dict(view_mode='grid', sort_by='title', sort_asc=True,
                   filter_status='all', filter_format='all', filter_group='', query='')))
    json_file(out / 'oracle.json', dict(version=1, count=1000, books=oracle))
    return out


def natural_key(title):
    # Token comparison is independent of the app's padded-string merge sort.
    folded = title.translate(str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                                         'abcdefghijklmnopqrstuvwxyz'))
    return tuple((1, int(part)) if part.isascii() and part.isdigit() else (0, part)
                 for part in re.split(r'([0-9]+)', folded) if part)


def expected(books, query='', status='all', fmt='all', group='', sort='title', asc=True):
    def lower(text):
        return text.translate(str.maketrans('ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                                            'abcdefghijklmnopqrstuvwxyz'))
    selected = [b for b in books if
                (not query or any(lower(query) in lower(v) for v in
                                  [b['title'], b['author'], ','.join(b['tags'])]))
                and (status == 'all' or b['status'] == status)
                and (fmt == 'all' or b['format'] == fmt)
                and (not group or group in b['group_ids'])]
    def key(book):
        if sort == 'recent':
            primary = book['last_opened_at']
        elif sort == 'imported':
            primary = book['added_order']
        else:
            primary = natural_key(book['title'])
        return primary, book['book_id']
    return [b['book_id'] for b in sorted(selected, key=key, reverse=not asc)]


def verify(out):
    out = Path(out)
    oracle = json.loads((out / 'oracle.json').read_text(encoding='utf-8'))
    index = json.loads((out / 'data/library.json').read_text(encoding='utf-8'))
    assert oracle['count'] == len(index['books']) == len(oracle['books']) == 1000
    assert len({b['book_id'] for b in index['books']}) == 1000
    assert len({b['managed_path'] for b in index['books']}) == 1000
    for stored, book in zip(index['books'], oracle['books']):
        assert all(stored[k] == book[k] for k in stored)
        blob = Path(stored['managed_path']).read_bytes()
        assert hashlib.sha256(blob).hexdigest() == book['sha256']
        assert len(blob) == stored['size']
        assert text_fingerprint(blob.decode('utf-8')) == stored['source_hash']
        meta = json.loads((out / 'data' / (book['book_id']+'.meta.json')).read_text(encoding='utf-8'))
        assert meta['source_sha256'] == stored['source_hash']
        chapter = meta['chapters'][0]
        assert blob[chapter['body_off']:chapter['body_off']+chapter['body_len']].decode().strip() == book['body']
    return oracle['books']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out-dir', required=True)
    args = parser.parse_args()
    output = generate(args.out_dir)
    rows = verify(output)
    scenarios = [dict(sort=sort, asc=asc) for sort in ['title', 'imported', 'recent']
                 for asc in [True, False]]
    scenarios += [dict(query=q) for q in ['中文', '同名书2', 'tag2', '张三', 'BOOK 1', '不存在']]
    scenarios += [dict(query='研究', status='reading', fmt='md', group='group-b')]
    json_file(output/'expected-orders.json', [dict(input=s, ids=expected(rows, **s)) for s in scenarios])
    print(json.dumps(dict(count=len(rows), scenarios=len(scenarios),
                          data=(output/'data').as_posix(), page_size=48), ensure_ascii=False))
