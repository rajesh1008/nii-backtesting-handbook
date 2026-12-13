"""C008 and later structural and landing tests. Run from the project directory."""
from pathlib import Path
import sys
sys.path.insert(0,".")
import json, re, fitz, subprocess, epubcheck
from lxml import html
from contextlib import redirect_stdout
from io import StringIO
def single(ext):
    x,=Path('dist').glob('*.'+ext)
    return x
doc=fitz.open(single('pdf'))
web=html.fromstring(single('html').read_text())
ids=web.xpath('//*[@id]/@id')
assert len(ids)==len(set(ids))
sections=sorted(Path('manuscript').glob('ch??-s??.md'))
starts={}
page_text=[' '.join(p.get_text().split()) for p in doc]
assert Path('data/attribution/practice.md').read_text().strip() in Path('manuscript/back.md').read_text()
assert Path('data/return19/papers.md').read_text().strip() in Path('manuscript/back.md').read_text()
for key in ('crossing-sheet','mere-extension','kiln-packet','mix-sheet','kiln-key','branch-practice','gate-repair','branch-key','exam-two','sedge-key','sedge-sheet','sedge-change','sedge-retest','baseline-key'):
    assert key in ids,key
for file in ('exam2/packet.md','exam2/sheet.md','exam2/change.md','exam2/retest.md','assessor/exam2/key.md','exam1/packet.md','exam1/change.md','exam1/retest.md','assessor/exam1/key.md'):
    assert Path(file).read_text().strip() in Path('manuscript/back.md').read_text(),file
for file in ('tern','tern_change'):
    assert Path('data/weir/'+file+'.md').read_text().strip() in Path('manuscript/back.md').read_text()
for key in ('weir-key','skerry-note','tern-paper','tern-change','tern-sheet','tern-key'):
    assert key in ids,key
assert Path('data/overnight/papers.md').read_text().strip() in Path('manuscript/back.md').read_text()
assert all(k in ids for k in ('night-sheet','larch-sheet','otter-sheet','night-key','larch-key','otter-key'))
for file in ('inlet' ,'inlet_change'):
    assert Path('data/vintage/'+file+'.md').read_text().strip() in Path('manuscript/back.md').read_text()
for key in ('inlet-paper','inlet-change','inlet-key','vintage-keys','alder-paper','talus-paper','exam-one','exam-change','exam-retest','exam-key','supp-task','supp-answer'):
    assert key in ids,key
for path in sections:
    number,key=re.search(r'^## ([0-9]+\.[0-9]+) .*?\{#(.*?)\}',path.read_text(),re.M).groups()
    title=' '.join(web.get_element_by_id(key).text_content().split())
    assert title.startswith(number+' ')
    pages=[i for i,p in enumerate(page_text) if title in p and 'Contents' not in p[:30]]
    assert pages,(number,title)
    starts[number]=pages[0]+1
assert list(starts.values())==sorted(set(starts.values()))
links=[link['page']+1 for page in doc if 'Contents' in page.get_text()[:30] for link in page.get_links() if link.get('page',-1)>=0]
assert set(starts.values())<=set(links),starts
env={}
buf=StringIO()
with redirect_stdout(buf):
    for path in sorted(Path('manuscript').glob('ch0[3456789]-s??.md')) + sorted(Path('manuscript').glob('ch1[01234]-s??.md')):
        for snippet in re.findall(r'```python\n(.*?)\n```',path.read_text(),re.S):exec(snippet,env)
jar=Path(epubcheck.__file__).with_name('epubcheck.jar')
v=subprocess.run(['java','-jar',str(jar),'--version'],text=True,capture_output=True)
out=dict(validator=(v.stdout+v.stderr).splitlines()[:2],session_landings=starts,chapters3_14_snippet_output=buf.getvalue(),html_unique_ids=len(ids))
Path('evidence/reader_check.json').write_text(json.dumps(out,indent=2))
print(out)
assert Path('data/response/papers.md').read_text().strip() in Path('manuscript/back.md').read_text()
assert all(k in ids for k in ('otter-defence','trial-paper','trial-key','price-paper'))
assert Path('data/continuity/papers.md').read_text().strip() in Path('manuscript/back.md').read_text()
assert all(k in ids for k in ('cohort-sheet','parameter22','sound22','sound22-change','plan22','continuity-key'))
