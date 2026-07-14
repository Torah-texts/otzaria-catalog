import io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
tree = open('compact_tree.json', encoding='utf-8').read()
tmpl = open('page_template.html', encoding='utf-8').read()
html = tmpl.replace('__TREE_DATA__', tree)
open('index.html','w',encoding='utf-8').write(html)
print('written', round(len(html.encode("utf-8"))/1e6,2), 'MB')
