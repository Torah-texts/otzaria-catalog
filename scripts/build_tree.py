import json, io, sys, unicodedata
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BS = chr(92)
def norm(s):
    s = unicodedata.normalize('NFC', s)
    s = ''.join(ch for ch in s if ch not in '‎‏‪‫‬﻿')
    return s.replace('"','').replace(chr(1524),'').strip()

cat = json.load(open('all_meta_paths.json', encoding='utf-8'))
meta = json.load(open('metadata.json', encoding='utf-8'))
newmeta = json.load(open('new_metadata.json', encoding='utf-8'))
man = json.load(open('download_manifest.json', encoding='utf-8'))
tree = json.load(open('tree.json', encoding='utf-8'))
srcs = {e['dest']: e['src'] for e in man}
order = {}
minfo = {}
for e in newmeta:
    t = e.get('title')
    if not t: continue
    if isinstance(e.get('order'),(int,float)): order[norm(t)] = e['order']
    minfo[norm(t)] = e
for e in meta:
    t = e.get('title')
    if not t: continue
    if isinstance(e.get('order'),(int,float)): order[norm(t)] = e['order']
    minfo[norm(t)] = e

def srcname(repo_path):
    for part in repo_path.split('/'):
        if part.endswith('ToOtzaria'): return part[:-len('ToOtzaria')]
        if part == 'SefariaToOtzria': return 'sefaria'
    return repo_path.split('/')[0]

root = {'n':'אוצריא','c':[],'b':[],'_i':{}}
def getnode(node,name):
    if name not in node['_i']:
        ch = {'n':name,'o':order.get(norm(name),999),'c':[],'b':[],'_i':{}}
        node['_i'][name]=ch; node['c'].append(ch)
    return node['_i'][name]

def addbook(rel, title, src_repo_path, source, desc=None, author=None, o=None):
    parts = rel.split('/')
    node = root
    for f in parts[:-1]:
        node = getnode(node,f)
    b = {'t': title, 'o': o if isinstance(o,(int,float)) else order.get(norm(title),999), 's': source or ''}
    if author: b['a'] = author
    if desc: b['d'] = desc
    if src_repo_path: b['p'] = src_repo_path
    node['b'].append(b)

used = set()
for e in cat:
    p = e.get('file_path')
    if not p: continue
    rel = p.replace(BS,'/')
    used.add(norm(rel))
    title = e.get('title') or rel.split('/')[-1].rsplit('.',1)[0]
    auth = ', '.join(a for a in (e.get('heAuthors') or []) if a) or None
    addbook(rel, title, srcs.get(rel), e.get('Sourcefolder'), e.get('heShortDesc'), auth, e.get('order'))

# extra txt books present in repo but absent from catalog metadata
seen = {}
for e in tree['tree']:
    if e['type'] != 'blob' or 'אוצריא/' not in e['path'] or not e['path'].endswith('.txt'): continue
    rel = e['path'].split('אוצריא/',1)[1]
    key = norm(rel)
    if key in used: continue
    prev = seen.get(key)
    if prev and '/לא ערוך/' not in prev and '/לא ערוך/' in e['path']: continue
    seen[key] = e['path']
extra = 0
for key, repo_path in seen.items():
    rel = repo_path.split('אוצריא/',1)[1]
    stem = rel.split('/')[-1].rsplit('.',1)[0]
    mi = minfo.get(norm(stem))
    desc = mi.get('heShortDesc') if mi else None
    addbook(rel, stem, repo_path, srcname(repo_path), desc)
    extra += 1
print('catalog books:', len(used), '| extra repo books added:', extra)

# top-level categories that exist only via extras go to the end (before אודות התוכנה)
known_tops = set()
for e in cat:
    p = e.get('file_path')
    if p: known_tops.add(p.replace(BS,'/').split('/')[0])
for child in root['c']:
    if child['n'] not in known_tops and child['o'] < 999:
        child['o'] = 999

def fin(n):
    n.pop('_i')
    n['c'].sort(key=lambda x:(x['o'],x['n']))
    n['b'].sort(key=lambda x:(x['o'],x['t']))
    for x in n['c']:
        fin(x); x.pop('o',None)
    for x in n['b']: x.pop('o',None)
fin(root)
out = json.dumps(root, ensure_ascii=False, separators=(',',':'))
open('compact_tree.json','w',encoding='utf-8').write(out)
def cnt(n): return len(n['b'])+sum(cnt(c) for c in n['c'])
print('total books in tree:', cnt(root), '| size:', round(len(out.encode('utf-8'))/1e6,2), 'MB')
