"""把用到的 ri 图标收进 src/assets/ri.json，断网可用。加了新图标后跑一次。"""
import re, json, glob
names = set()
for f in glob.glob('src/**/*.vue', recursive=True) + glob.glob('src/**/*.ts', recursive=True) + glob.glob('src/**/*.js', recursive=True):
    names |= set(re.findall(r'ri:([a-z0-9-]+)', open(f, encoding='utf-8').read()))
ri = json.load(open('node_modules/@iconify-json/ri/icons.json'))
ic = {n: ri['icons'][n] for n in names if n in ri['icons']}
al = {n: ri['aliases'][n] for n in names if n in ri.get('aliases', {})}
json.dump({'prefix': 'ri', 'icons': ic, 'aliases': al, 'width': ri['width'], 'height': ri['height']}, open('src/assets/ri.json', 'w'))
print(len(ic), '缺', [n for n in names if n not in ic and n not in al])
