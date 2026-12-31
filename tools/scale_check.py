"""Repeatable synthetic retrieval check. No model or network calls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from planfirst.docs import build_index, search_docs
from planfirst.context import search_context
import json

def check():
    with TemporaryDirectory() as folder:
        base = Path(folder)
        source = base/'source'
        docs = base/'docs'
        db = base/'demo.db'
        docs.mkdir()
        source.mkdir()
        for i in range(5000):
            (docs/f'guide{i}.md').write_text(f'Guide {i}\nCase PF{i:05d} environment check.')
        info = build_index(docs,db)
        assert info['files'] == 5000
        for i in range(0,5000,50):
            found = search_docs(db,f'PF{i:05d}')
            assert len(found)==1 and found[0]['path']==f'guide{i}.md'
        body = ''.join(f'item_{i:05d} = {i}\n' for i in range(10000))
        (source/'inventory.py').write_text(body)
        excerpt = search_context(source,'item_05000',max_chars=300)
        assert 'item_05000 = 5000' in excerpt['text']
        print(json.dumps({'synthetic_docs':info['files'],'successful_queries':100,
                          'source_chars':excerpt['chars_scanned'],
                          'excerpt_chars':len(excerpt['text']),'lines':excerpt['text'].splitlines()},indent=2))

if __name__ == '__main__':
    check()
