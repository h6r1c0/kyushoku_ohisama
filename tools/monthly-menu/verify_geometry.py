"""Usage: python verify_geometry.py candidate.pdf [geometry.json]"""
import sys,json,pathlib,fitz
ref=json.loads(pathlib.Path(sys.argv[2] if len(sys.argv)>2 else pathlib.Path(__file__).with_name('geometry.json')).read_text())
def geom(pg):
    return [{'type':x['type'],'width':x['width'],'dashes':x['dashes'],'items':[[str(v) for v in i] for i in x['items']]} for x in pg.get_drawings()]
with fitz.open(sys.argv[1]) as doc:
    actual=[{'size':list(p.rect),'drawings':geom(p)} for p in doc]
    if actual != ref['pages']:
        sys.exit('FAIL: page size or drawing geometry differs from approved reference')
    print('PASS: two pages; all 218 drawing elements match the approved reference')
