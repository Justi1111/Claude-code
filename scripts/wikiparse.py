"""Generic parser of osu! wiki HTML: yields headings, paragraphs and tables with cell text/links/flags."""
import re, html
from html.parser import HTMLParser

class Wiki(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True)
        s.items=[]  # ('h',level,id,text) | ('p',text,links) | ('table',rows)
        s.ina=False; s.cur=None; s.rows=None; s.row=None; s.cell=None; s.inh=None; s.inp=None; s.lastli=None
    def handle_starttag(s,t,a):
        a=dict(a)
        if t in('h1','h2','h3','h4'): s.inh=[int(t[1]),a.get('id',''),'']
        elif t=='table': s.rows=[]
        elif t=='tr' and s.rows is not None: s.row=[]
        elif t in('td','th') and s.row is not None: s.cell={'text':'','links':[],'flags':[],'bold':False}
        elif t in('p','li') and s.rows is None: s.inp={'text':'','links':[]}
        elif t=='a':
            tgt=s.cell or s.inp
            if tgt is not None: tgt['links'].append([a.get('href',''),'']); s.ina=True
        elif t=='span' and s.cell is not None and 'flag-country' in a.get('class',''):
            s.cell['flags'].append(a.get('title','')); m=re.search(r'flags/([0-9a-f]+)-([0-9a-f]+)\.svg',a.get('style','')); s.cell.setdefault('fcodes',[]).append(''.join(chr(int(x,16)-0x1f1e6+65) for x in m.groups()) if m else '')
        elif t in('strong','b') and s.cell is not None: s.cell['bold']=True
        elif t=='br' and s.cell is not None: s.cell['text']+='\n'
    def handle_endtag(s,t):
        if t=='a': s.ina=False
        if t in('h1','h2','h3','h4') and s.inh:
            s.items.append(('h',s.inh[0],s.inh[1],s.inh[2].strip())); s.inh=None
        elif t in('td','th') and s.cell is not None:
            s.cell['text']=re.sub(r'[ \t]+',' ',s.cell['text']).strip(); s.row.append(s.cell); s.cell=None
        elif t=='tr' and s.row is not None: s.rows.append(s.row); s.row=None
        elif t=='table' and s.rows is not None: s.items.append(('table',s.rows)); s.rows=None
        elif t in('p','li') and s.inp is not None:
            s.inp['text']=s.inp['text'].strip(); s.items.append(('p',s.inp)); s.inp=None
    def handle_data(s,d):
        if s.inh is not None: s.inh[2]+=d
        if s.cell is not None:
            s.cell['text']+=d
            if s.cell['links'] and s.ina: s.cell['links'][-1][1]+=d
        elif s.inp is not None:
            s.inp['text']+=d
            if s.inp['links'] and s.ina: s.inp['links'][-1][1]+=d

def parse(path):
    p=Wiki(); p.feed(open(path,encoding='utf-8').read()); return p.items
