"""离线课件、知识卡、练习与原页查询。"""
import argparse,hashlib,json,math,re,sqlite3,sys,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'database'/'course.json').read_text('utf8'))
SYMBOLS=json.loads((ROOT/'database'/'symbols.json').read_text('utf8'))
ALIASES={
'K4-08':'甩尾 刹车跑偏 后轮抱死', 'K5-14':'推头 弯中给油 转向不足','K5-04':'转向过度 过度转向 临界车速',
'K5-03':'不足转向 转向不足 稳定性因子','K5-06':'横摆增益 横摆角速度增益','K5-08':'自行车模型 单轨模型 线性二自由度',
'K4-05':'利用附着系数 最小附着系数','K4-06':'不抱死最大制动强度','K4-12':'电液复合制动 制动能量回收',
'K7-01':'1/4车 四分之一悬架 平顺性','K7-02':'固有频率 双质量','K7-07':'舒适性 均方根 RMS',
'K6-10':'侧翻 翻车 横向载荷转移率','K6-06':'防倾杆 稳定杆','K2-05':'滑移率 滑转率 空转','K2-10':'摩擦圆 附着椭圆',
'K3-12':'电机匹配 减速比 最高车速','K3-05':'风阻 行驶阻力','K3-10':'电耗 回收电量','K5-11':'特征根 阻尼比'}
ALIASES.update({
'K2-13':'附着椭圆怎么读 侧向余量 复合工况',
'K3-15':'理想动力装置特性 电动机工作特性 恒转矩 恒功率',
'K3-16':'五挡工作范围最大 为什么5挡工作范围最大 等比数列 换挡 等比分配的优点',
'K3-17':'减小空气阻力 风阻 减阻措施 空气阻力分类 尾涡',
'K3-18':'道路阻力系数 坡度阻力 负坡度',
'K3-19':'一挡一定比二挡加速快吗 1挡加速能力一定比2挡强吗 一档和二档 加速阻力 δ的推导',
'K3-20':'动力性三图 动力特性图 驱动力图怎么画 后备功率 功率平衡图',
'K3-21':'最大爬坡度 回代转速 恒转矩区',
'K3-22':'13.52 20.38 20kW 额定功率怎么算 高速功率',
'K3-23':'峰值功率核算 零百加速 0.36',
'K4-14':'f线 r线 I线 怎么画制动力分配图',
'K4-15':'满载空载 同步附着 制动效率',
'K4-16':'MFDD 平均充分发出的减速度 平均减速度 25.92',
'K4-17':'效能恒定性 热衰退 水衰退 涉水 Kef',
'K4-18':'Brake pull Brake drift 制动跑偏 制动侧滑 左右制动力差'
})

def note_guide(code, chapter, student, follow, only, limit):
    records=DATA['notes']
    if code not in ('','A','B') and code not in records:
        raise ValueError('请用 A、B 或两位图号，如 A11、B05。')
    count=0
    seen=set()
    for tag,entry in records.items():
        if not tag.startswith(code):continue
        ids=[k for k in entry['cards'] if not chapter or DATA['cards'][k]['ch']==chapter]
        if not ids and (chapter or student):continue
        if not student:
            print(tag,entry['title'],'对应页',entry['ref'] or '概览', '知识卡', ' '.join(ids) or '无', '原创练习',' '.join(entry['problems']) or '—')
            count+=1
            if code==tag:
                for cid in ids:print(render(cid,DATA['cards'][cid],False,follow,only))
        else:
            for cid in ids:
                if cid in seen:continue
                seen.add(cid)
                print(tag,render(cid,DATA['cards'][cid],True,follow,only))
                count+=1
                if count>=(limit or 1):return
        if limit and count>=limit:return
    if not count:print('该图或该章节没有匹配的练习，请查 A02 的提纲或 B 的补充。')

def project(path=None):
    if path:return Path(path).expanduser().resolve()
    for start in (Path.cwd(),ROOT):
        for p in (start,*start.parents):
            if (p/'老版本PPT').is_dir():return p
def status(base):
    print('离线库', '  '.join(f'{k} {len(v)}' for k,v in DATA.items()))
    print('本机目录',base or '未连接，保留知识、页码、练习与计算能力。可用 --root 指定课程根目录。')
    if base:
        for k,x in DATA['docs'].items():
            p=base/'老版本PPT'/x['name']
            st='缺失' if not p.is_file() else '一致' if hashlib.sha256(p.read_bytes()).hexdigest()==x['sha256'] else '版本改变，请重查页码'
            print(k,x['name'],x['pages'],st)
        print('本机识别库', (base/'汽车动力学资料库'/'原页索引.sqlite').is_file())
def norm(s):
    return ''.join(unicodedata.normalize('NFKC',s).lower().split()).replace('刹车','制动').replace('档','挡')
def score(query,title,detail):
    if not query:return 1
    a,b=norm(title),norm(detail)
    val=0
    for t in query.split():
        t=norm(t)
        for filler in ['为什么','怎么理解','到底','请问','怎么求','怎么计算','怎么','如何','车会','我想知道','汽车会','是不是','什么是']:
            if len(t)>len(filler):t=t.replace(filler,'')
        if not t:continue
        if t in a:val+=40+10*(t==a)
        elif t in b:val+=10
        elif len(t)>2:
            g=set(t[i:i+2] for i in range(len(t)-1))
            val+=sum((4 if x in a else 1 if x in b else 0) for x in g)/len(g)
    return val
def render(k,v,student=False,follow=False,only=False):
    if k[0]=='K':
        s=[k+'　'+v['q']]
        if only:s=[k]
        if not student and not only:s.extend([v['answer'],'易错处　'+v['pitfall']])
        if follow or only:s+=['追问　'+v['follow']]+([] if student else [v['key']])
        if not student:s+=['出处　'+v['ref']]
    elif k[0]=='Q':
        s=[k+'　'+v['q']]
        if not student:
            s+= [f'{p} 分　{x}' for p,x in v['rubric']]+['原创练习　'+v['card']+'　'+v['ref']]
    else:
        s=[f"{k}　题面见 {v['ref']}　{v['title']}"]
        if not student:s+=['参考讲评　'+v['note'],'参看　'+v['basis']]
    return '\n'.join(s)
def grade(v,marks):
    rubric=v['rubric']
    if len(marks)!=len(rubric) or any(not math.isfinite(p) or p<0 or p>m for p,(m,_) in zip(marks,rubric)):
        raise ValueError('请按评分项输入人工得分，各项满分为 '+str([m for m,_ in rubric]))
    missing=next((i for i,(p,(m,_)) in enumerate(zip(marks,rubric)) if p<m),None)
    return f'建议得分 {sum(marks):g}/{sum(m for m,_ in rubric)}　'+('所有步骤得分完整' if missing is None else f'先复核第 {missing+1} 步　{rubric[missing][1]}')
def output_page(base,key,out):
    if key not in DATA['pages']:raise ValueError('页码不存在，请按 5A:10 的形式指定 PDF 物理页。')
    d,n=key.split(':');x=DATA['docs'][d]
    print(key, x['name'], DATA['pages'][key])
    if not out:return
    if not base:raise ValueError('原页需本机资料。用 --root 指向包含老版本PPT的课程目录。')
    f=base/'老版本PPT'/x['name']
    if hashlib.sha256(f.read_bytes()).hexdigest()!=x['sha256']:raise ValueError('原件版本已改变，请先核对文件与页码。')
    import pypdfium2 as pdf
    from PIL import Image
    out=Path(out)
    if out.suffix.lower()!='.png':raise ValueError('输出扩展名须为 .png')
    with pdf.PdfDocument(f) as doc:
        page=doc[int(n)-1]
        im=max(page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_IMAGE]),key=lambda i:i.get_px_size()[0]).get_bitmap().to_pil().convert('RGB')
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as stream:im.save(stream,format='PNG')
        print(out.resolve())
def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['source-status','source-page','source-search','outline','search','symbols','get','questions','review','quiz','grade','notes'])
    p.add_argument('term',nargs='?',default='')
    p.add_argument('scores',nargs='*',type=float)
    p.add_argument('--chapter',type=int,choices=range(2,8))
    p.add_argument('--section');p.add_argument('--root');p.add_argument('--out');p.add_argument('--limit',type=int)
    p.add_argument('--student',action='store_true');p.add_argument('--follow',action='store_true')
    p.add_argument('--follow-only',action='store_true');p.add_argument('--ocr',action='store_true')
    a=p.parse_args();m=a.mode;term=a.term.strip();key=term.upper();base=project(a.root)
    if a.student and (a.ocr or m=='grade'):p.error('学生模式不显示识别文本与评分。')
    if m=='notes':
        return note_guide(key,a.chapter,a.student,a.follow,a.follow_only,a.limit)
    if m=='symbols':
        for ch,names,desc,unit,cid in SYMBOLS:
            if a.chapter and a.chapter!=ch:continue
            if term and norm(term) not in [norm(x) for x in names.split()] and norm(term) not in norm(desc):continue
            print(ch,names,desc,unit,cid)
        return
    if m=='source-status':return status(base)
    if m=='source-page':return output_page(base,key,a.out)
    if m=='source-search':
        raw={}
        if a.ocr:
            file=base/'汽车动力学资料库'/'原页索引.sqlite' if base else None
            if not file or not file.is_file():p.error('未连接本机识别库，请移除 --ocr 或指定 --root。')
            con=sqlite3.connect(file.as_uri()+'?mode=ro',uri=True)
            raw=dict(con.execute('SELECT id,ocr FROM slides'));con.close()
        found=[]
        for k,t in DATA['pages'].items():
            if a.chapter and int(k[0])!=a.chapter:continue
            body=raw.get(k,'')
            r=score(term,t,body)
            if r:found.append((r,k,t,body))
        for _,k,t,b in sorted(found,key=lambda x:-x[0])[:a.limit or 8]:
            print(k,t,DATA['docs'][k.split(':')[0]]['name'])
            if b:print('识别稿，公式需对图　',b.replace('\n',' ')[:350])
        if not found:print('未找到相应页签。')
        return
    pool={**DATA['cards'],**DATA['problems'],**DATA['quiz']}
    if m=='grade':
        if key not in DATA['problems']:p.error('请指定原创题号，例如 Q4-02。')
        return print(grade(pool[key],a.scores))
    if m=='get':
        if key not in pool:p.error('没有该编号，请先 search 或 outline。')
        return print(render(key,pool[key],a.student,a.follow,a.follow_only))
    prefix={'quiz':'S','questions':'Q','outline':'K','review':'K'}.get(m)
    found=[]
    for k,v in pool.items():
        if prefix and not k.startswith(prefix):continue
        if a.chapter and v['ch']!=a.chapter:continue
        if a.section and v.get('sec',pool.get(v.get('card'),{}).get('sec'))!=a.section:continue
        if key in pool and k!=key:continue
        title=v.get('title',v.get('q',''))
        r=score(term,title+' '+ALIASES.get(k,''),render(k,v,a.student,True))
        if key==k:r=500
        if term and any(ref==k and norm(term) in [norm(x) for x in aliases.split()] for _,aliases,_,_,ref in SYMBOLS):r+=80
        if r:found.append((r,k,v,title))
    cap=a.limit or (1 if m=='review' and a.student else 6 if m=='search' else len(found))
    for _,k,v,t in sorted(found,key=lambda x:-x[0])[:cap]:
        if m in ('search','outline') and not a.student:print(k,v.get('sec',''),t,'　',v['ref'])
        else:print(render(k,v,a.student,a.follow,a.follow_only)+'\n')
    if not found:print('无匹配条目。可改用 source-search。')
if __name__=='__main__':
    try:run()
    except (ValueError,ImportError,OSError,sqlite3.Error) as e:sys.exit(str(e))
