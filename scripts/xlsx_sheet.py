"""Google Sheets via xlsx export (stdlib): keeps cell HYPERLINKS (mp links hidden behind "MP LINK" text, profile links),
which the CSV export drops.  xl_get(sid) -> path of cached xlsx (RAW/xlsx/<sid>.xlsx) | None; sheets(), sst(), sheet_rows()."""
import zipfile,re,os,subprocess,json,time,html
import common
RAW=os.path.join(common.RAW,'xlsx')
os.makedirs(RAW,exist_ok=True)
def xl_get(sid):
    p=f'{RAW}/{sid}.xlsx'
    if os.path.exists(p) and os.path.getsize(p)>1000: return p
    time.sleep(1.05)
    r=subprocess.run(['curl','-s','-L','--max-time','120','-o',p,'-w','%{http_code}',f'https://docs.google.com/spreadsheets/d/{sid}/export?format=xlsx'],capture_output=True)
    code=r.stdout.decode()
    if code!='200' or not zipfile.is_zipfile(p):
        open(p+'.fail','w').write(code); 
        if os.path.exists(p): os.remove(p)
        return None
    return p
def sheets(z):
    wb=z.read('xl/workbook.xml').decode(); rel=z.read('xl/_rels/workbook.xml.rels').decode()
    rm=dict(re.findall(r'<Relationship [^>]*?Id="([^"]+)"[^>]*?Target="([^"]+)"',rel)); rm.update({a:b for b,a in re.findall(r'<Relationship [^>]*?Target="([^"]+)"[^>]*?Id="([^"]+)"',rel)})
    out=[]
    for m in re.finditer(r'<sheet [^>]*?name="([^"]*)"[^>]*?r:id="([^"]+)"',wb):
        tg=rm[m.group(2)]; out.append((html.unescape(m.group(1)),'xl/'+tg.lstrip('/').replace('xl/','')))
    return out
def sst(z):
    if 'xl/sharedStrings.xml' not in z.namelist(): return []
    t=z.read('xl/sharedStrings.xml').decode()
    return [html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>',si,re.S))) for si in re.findall(r'<si>(.*?)</si>',t,re.S)]
def colnum(c):
    n=0
    for ch in c: n=n*26+ord(ch)-64
    return n
def sheet_rows(z,path,ss):
    """-> rows: {rownum:{colnum:text}}, links: [(rownum,colnum,url)]"""
    x=z.read(path).decode(); rows={}
    for rm in re.finditer(r'<row [^>]*?r="(\d+)"[^>]*?>(.*?)</row>',x,re.S):
        r=int(rm.group(1)); d={}
        for cm in re.finditer(r'<c r="([A-Z]+)\d+"([^>]*?)(?:/>|>(.*?)</c>)',rm.group(2),re.S):
            body=cm.group(3) or ''; attrs=cm.group(2)
            v=re.search(r'<v>(.*?)</v>',body,re.S)
            if 't="s"' in attrs and v: s=ss[int(v.group(1))]
            elif 't="inlineStr"' in attrs: s=html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>',body,re.S)))
            elif v: s=html.unescape(v.group(1))
            else: s=''
            if s.strip(): d[colnum(cm.group(1))]=s.strip()
        if d: rows[r]=d
    links=[]
    relp=path.replace('worksheets/','worksheets/_rels/')+'.rels'
    if relp in z.namelist():
        rel=z.read(relp).decode(); rid={}
        for m in re.finditer(r'<Relationship ([^>]*)/?>',rel):
            a=m.group(1); i=re.search(r'Id="([^"]+)"',a); t=re.search(r'Target="([^"]+)"',a)
            if i and t: rid[i.group(1)]=html.unescape(t.group(1))
        for m in re.finditer(r'<hyperlink ([^>]*)/?>',x):
            a=m.group(1); rf=re.search(r'ref="([A-Z]+)(\d+)',a); ri=re.search(r'r:id="([^"]+)"',a)
            if rf and ri and ri.group(1) in rid: links.append((int(rf.group(2)),colnum(rf.group(1)),rid[ri.group(1)]))
    return rows,links
