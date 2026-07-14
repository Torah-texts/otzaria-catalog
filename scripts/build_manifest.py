import json, io, sys, unicodedata
from urllib.parse import quote
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BS = chr(92)
COMMIT = "7b4a085967ad37106de331bd41a921636c02c54a"
RAW = f"https://raw.githubusercontent.com/Torah-texts/otzaria-library/{COMMIT}/"

def norm(s):
    s = unicodedata.normalize('NFC', s)
    return ''.join(ch for ch in s if ch not in '‎‏‪‫‬﻿')

SRCMAP = {  # Sourcefolder -> repo top-dir hint
 'sefaria':'sefariaToOtzaria','Dicta':'DictaToOtzaria','OnYourWay':'OnYourWayToOtzaria',
 'ToratEmet':'ToratEmetToOtzaria','MoreBooks':'MoreBooks','Orayta':'OraytaToOtzaria',
 'wiki_jewish_books':'wikiJewishBooksToOtzaria','wikiSource':'wikisourceToOtzaria',
 'Pninim':'pninimToOtzaria','Tashma':'tashmaToOtzaria','Ben-Yehuda':'Ben-YehudaToOtzaria'}

tree = json.load(open('tree.json', encoding='utf-8'))
# map: normalized rel path (after אוצריא/) -> list of (repo_path, size)
repo = {}
for e in tree['tree']:
    if e['type'] != 'blob' or 'אוצריא/' not in e['path']: continue
    rel = e['path'].split('אוצריא/', 1)[1]
    repo.setdefault(norm(rel), []).append((e['path'], e['size']))

cat = json.load(open('all_meta_paths.json', encoding='utf-8'))
manifest, missing, dup_resolved = [], [], 0
for b in cat:
    p = b.get('file_path')
    if not p: continue
    rel = p.replace(BS, '/')
    cands = repo.get(norm(rel))
    if not cands:
        missing.append(rel); continue
    if len(cands) > 1:
        dup_resolved += 1
        hint = SRCMAP.get(b.get('Sourcefolder') or '', '')
        def score(c):
            path = c[0]
            s = 0
            if hint and path.startswith(hint + '/'): s -= 10
            if '/לא ערוך/' in path: s += 5
            if path.startswith('extraBooks/'): s -= 3
            return (s, -c[1])
        cands = sorted(cands, key=score)
    src, size = cands[0]
    manifest.append({'dest': rel, 'src': src, 'size': size,
                     'url': RAW + quote(src), 'source': b.get('Sourcefolder')})

print('to download:', len(manifest), f'{sum(m["size"] for m in manifest)/1e9:.2f} GB')
print('duplicates resolved:', dup_resolved, '| still missing:', len(missing))
for m in missing[:10]: print('  miss:', m[:110])
json.dump(manifest, open('download_manifest.json','w',encoding='utf-8'), ensure_ascii=False)
json.dump(missing, open('missing_books.json','w',encoding='utf-8'), ensure_ascii=False)
