"""按题号或自拟 JSON 生成分离的学生作业与参考解。默认生成 Markdown，--docx 附可编辑 Word。"""
import argparse,io,json,sys,zipfile
from pathlib import Path
from knowledge import DATA
from xml.etree import ElementTree as ET
FORMULAS={'K2-02':['fR','e','rw'],'K3-04':['Ft','T i η','r'],'K3-05':['Fw','ρ Cd A v²','2'],
 'K4-02':['Fz₁','G (b + z h)','L'],'K4-07':['s','v²','2d',' + v (t₀ + tr / 2)'],
 'K4-10':['ω̇','Fx r − Tb','Iw'],'K5-03':['K','m (b/Cf − a/Cr)','L²'],
 'K5-06':['r','u δ','L (1 + K u²)'],'K5-11':['ζ','−Re(λ)','|λ|'],
 'K6-02':['Kφ','kw B²','2'],'K6-05':['ΔF','Mφ','B'],'K7-03':['Z₂ / Z₁','K','K − m₂ ω²']}
FORMULAS.update({
 'K3-16':['U','0.377 r n','i'],
 'K3-19':['a','Ft − F阻','δ m'],
 'K3-20':['D','Ft − Fw','G'],
 'K3-21':['n','U i','0.377 r'],
 'K3-22':['P轴','F需 U','3600 η'],
 'K4-14':['β同步','X','X + Y'],
 'K4-16':['MFDD','Vb² − Ve²','25.92 (se − sb)'],
 'K4-17':['Kef','Tμ','F推 r效'],
 'K4-18':['Mz','B (BL − BR)','2']
})
FORMULAS.update({
 'K1-05':['tan β','v','u','　用 atan2 判象限'],
 'K2-17':['α₀','−Fγ','kα'], 'K2-19':['σ','ln(A₀/AN)','Δt'],
 'K2-22':['λ','μ Fz','2 √(X² + Y²)'],
 'K3-24':['η','TT nT','TP nP'],
 'K3-26':['Δt','ΔU','7.2',' (1/a₁ + 1/a₂)'],
 'K3-31':['e','Gf + CdA U²/21.15','3.6 η',' + 1000 P₀/U'],
 'K4-22':['s','v − r ω','v'], 'K4-25':['z','BZ + BA','GZ + GA'],
 'K5-16':['tan δᵢ','L','R − B/2'],
 'K5-20':['dδA / dx','gL','u²'], 'K5-21':['r∞','u δ','L'],
 'K5-27':['Ff','b m ay − M','L']})
def get_items(ids=None,file=None,student=False):
    if file:
        user=json.loads(Path(file).read_text('utf-8-sig'))
        if not isinstance(user,list) or not user:raise ValueError('请提供非空题目数组。')
        entries=[('D'+str(i),item) for i,item in enumerate(user,1)]
    else:
        if len(ids)!=len(set(ids)):raise ValueError('题号重复。')
        entries=[]
        for key in ids:
            if key not in DATA['problems']:raise ValueError('没有该题号 '+key)
            entries.append((key,DATA['problems'][key]))
    for key,item in entries:
        if not isinstance(item,dict) or not isinstance(item.get('q'),str) or not item['q'].strip():raise ValueError('缺题干。')
        if not item.get('rubric'):
            if not student:raise ValueError('导出答案时需提供 rubric。')
            if 'points' in item and (type(item['points'])!=int or item['points']<=0):raise ValueError('分值须为正整数。')
            continue
        if any(type(n)!=int or n<1 or not isinstance(t,str) or not t.strip() for n,t in item['rubric']):raise ValueError('评分项需要正整数分与文字。')
        f=item.get('equation')
        if f is not None and (not isinstance(f,list) or len(f) not in (3,4) or not all(isinstance(t,str) and t.strip() for t in f)):raise ValueError('分式需要左端、分子、分母，可加尾项。')
    return entries
def points(item):return sum(n for n,_ in item['rubric']) if item.get('rubric') else item.get('points')
def mathline(p,f):
    from docx.oxml import OxmlElement
    def node(parent,name):
        v=OxmlElement('m:'+name);parent.append(v);return v
    def add(parent,s):
        r=node(parent,'r');t=node(r,'t');t.text=s
    m=node(p._p,'oMath');add(m,f[0]+' = ')
    frac=node(m,'f');add(node(frac,'num'),f[1]);add(node(frac,'den'),f[2])
    if len(f)>3:add(m,f[3])
def make_docx(parts):
    from docx import Document
    from docx.oxml.ns import qn
    from docx.shared import Pt,RGBColor,Inches
    doc=Document()
    sec=doc.sections[0];sec.page_width=Inches(8.5);sec.page_height=Inches(11)
    sec.left_margin=sec.right_margin=sec.top_margin=sec.bottom_margin=Inches(1)
    for name,size in [('Normal',12),('Title',18),('Heading 1',14)]:
        s=doc.styles[name];s.font.name='Times New Roman';s.font.size=Pt(size)
        s.font.bold=name!='Normal';s.font.color.rgb=RGBColor(0,0,0)
        r=s.element.get_or_add_rPr().rFonts
        for a in list(r.attrib):
            if 'theme' in a.lower():del r.attrib[a]
        r.set(qn('w:eastAsia'),'宋体' if name=='Normal' else '黑体')
        for b in s.element.xpath('./w:pPr/w:pBdr'):b.getparent().remove(b)
        fmt=s.paragraph_format;fmt.line_spacing=1.16;fmt.space_before=Pt(10 if name=='Heading 1' else 0);fmt.space_after=Pt(6)
    for kind,s in parts:
        if kind=='formula':
            p=doc.add_paragraph();mathline(p,s);p.paragraph_format.keep_with_next=True
        else:
            p=doc.add_paragraph(s,style={'title':'Title','h':'Heading 1'}.get(kind,'Normal'))
            p.paragraph_format.keep_together=True
            if kind=='title':p.alignment=1
            if kind=='h':p.paragraph_format.keep_with_next=True
            if kind=='source':
                p.runs[0].font.size=Pt(10)
    b=io.BytesIO();doc.save(b)
    with zipfile.ZipFile(b) as z:
        xml=ET.fromstring(z.read('word/document.xml'))
        if len(xml.findall('.//{*}oMath'))!=sum(kind=='formula' for kind,_ in parts):raise ValueError('公式结构有误')
    return b.getvalue()
def parts_for(items,title,teacher):
    parts=[('title',title+('　参考解与建议评分' if teacher else '　作业题'))]
    weights=[points(v) for _,v in items]
    scoreline=f'，满分 {sum(weights)} 分' if None not in weights else ''
    parts.append(('note',f'共 {len(items)} 题{scoreline}。'+('符号一致、条件相同的等价推导同样给分。' if teacher else '写出主要推导、代入过程与结果单位。')))
    for i,(key,v) in enumerate(items,1):
        head=f'第 {i} 题'+(f'　{points(v)} 分' if points(v) is not None else '')
        parts.append(('h',head))
        if not teacher:parts.append(('text',v['q']));continue
        eq=v.get('equation',FORMULAS.get(v.get('card')) if key.startswith('Q') else None)
        if eq:parts.append(('formula',eq))
        for n,t in v['rubric']:parts.append(('text',f'〔{n} 分〕{t}'))
        if key.startswith('V'):
            parts.append(('source','换参依据　'+v['source']+'　'+v['card']))
        if key.startswith('Q'):
            refs=[]
            for tag in v['ref'].split(','):
                d,r=tag.split(':');refs.append(d+' '+DATA['docs'][d]['name'][:-4]+' 第 '+r+' 页')
            if v.get('latest') and v['latest']!=v['ref']:refs.insert(0,'新版联读 '+v['latest'])
            parts.append(('source','参看　'+'，'.join(refs)))
    return parts
def export(items,out,title,student=False,docx=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    results={}
    for teacher in ([False] if student else [False,True]):
        name='参考解与评分' if teacher else '作业题'
        parts=parts_for(items,title,teacher)
        lines=[]
        for k,s in parts:
            if k=='formula':s=f'{s[0]} = ({s[1]}) / ({s[2]})'+(s[3] if len(s)>3 else '')
            lines.append({'title':'# ','h':'## '}.get(k,'')+s)
        results[out/(name+'.md')]=('\n\n'.join(lines)+'\n').encode()
        if docx:results[out/(name+'.docx')]=make_docx(parts)
    for path in results:
        if path.exists():raise ValueError('避免覆盖已有作业，请指定新目录。')
    for path,b in results.items():
        with path.open('xb') as stream:stream.write(b)
    return list(results)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    ch=p.add_mutually_exclusive_group(required=True)
    ch.add_argument('--ids',nargs='+');ch.add_argument('--draft');ch.add_argument('--chapter',type=int,choices=range(1,8))
    p.add_argument('--title',default='汽车动力学');p.add_argument('--out',required=True)
    p.add_argument('--student-only',action='store_true');p.add_argument('--docx',action='store_true')
    a=p.parse_args()
    try:
        ids=a.ids if not a.chapter else [k for k,v in DATA['problems'].items() if v['ch']==a.chapter]
        for path in export(get_items(ids,a.draft,a.student_only),a.out,a.title,a.student_only,a.docx):print(path.resolve())
    except (ValueError,ImportError,KeyError,OSError,AttributeError,TypeError) as e:sys.exit(str(e))
