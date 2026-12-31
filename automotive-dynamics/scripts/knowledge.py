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


ALIASES.update({
 'K1-01':'汽车动力学的含义 研究内容 六大领域', 'K1-02':'历史 发展历程 Olley Lanchester 三阶段',
 'K1-03':'现代底盘控制系统 闭环 轮胎力', 'K1-04':'车辆坐标系 三坐标系 六分力 车辆坐标系及术语',
 'K1-05':'方位角 汽车行进方向角 航向角 轨迹方向 质心侧偏角', 'K1-06':'地面坐标 速度投影 车体系',
 'K1-07':'向心加速度 科氏项 旋转基底', 'K1-08':'驾驶人汽车环境 线控 X-by-Wire 主观评价',
 'K2-14':'轮心速度 有效滚动半径','K2-15':'迟滞回线 节油','K2-16':'轮荷敏感性 轮荷转移',
 'K2-17':'外倾推力 零侧偏 N/° 转为 N/rad','K2-18':'轻制动 回正力矩为何减小',
 'K2-19':'下抛试验 对数衰减 阻尼系数 对数减量','K2-20':'转鼓 滚动动刚度','K2-21':'Fiala UA',
 'K2-22':'Dugoff 联合滑移','K2-23':'Magic Formula 魔术公式 参数 BCD',
 'K3-24':'透过度 泵轮系数','K3-25':'顶风 迎风 逆风','K3-26':'加速度倒数曲线 积分',
 'K3-27':'坡度精确解','K3-28':'前驱 后驱 加速度 附着极限','K3-29':'比油耗 单位换算',
 'K3-30':'回收效率 分段电耗','K3-31':'越慢越省电 车速越低电耗越低 速度越慢越耗电 车速越低越省电吗 电动车 经济车速 低速电耗 开空调',
 'K3-32':'5.6 传动比 电机转速超限','K3-33':'520V 160串 162kWh 额定电压','K3-34':'寄生功率 负驱动力',
 'K4-19':'0.39 首次抱死 制动过程','K4-20':'并联制动力分配 0.15 串联制动 回收优先',
 'K4-21':'半建压时间 踩踏板','K4-22':'ABS 单轮 滑移率导数 下降支','K4-23':'ABS 门限值 高附着 低附着',
 'K4-24':'对开路面 三通道 低选 EBD','K4-25':'全挂车 辕杆力 关联力 折叠','K4-26':'半挂车 垂向力',
 'K5-16':'内轮差 轮迹偏移 阿克曼','K5-17':'侧偏刚度正负 负斜率','K5-18':'改装电动车 后轮刚度',
 'K5-19':'质心侧偏角为零 零侧偏车速','K5-20':'SAE 中性点 临界点 局部斜率',
 'K5-21':'中性转向除零 消元 ak1-bk2 特征方程','K5-22':'峰稳比 120% 超调量 反应时间',
 'K5-23':'横摆频响 传递函数 共振峰 五个参数','K5-24':'蛇形试验 迟滞环 On Center','K5-25':'运动干涉 前束',
 'K5-26':'卷入 收油 发动机制动 弯中松油门','K5-27':'附加横摆力偶 力矩分配 纠偏 ESP'})
def refs(v):
    r=v['ref'];new=v.get('latest')
    return new+'　原依据 '+r if new and new!=r else r

def matches(tag,edition):
    return edition=='all' or (tag.split(':')[0].endswith('N') == (edition=='latest'))

def page_key(term,chapter=None):
    t=term.upper().replace('：',':').strip()
    t=re.sub(r'\s+', '', t).translate(str.maketrans('零一二三四五六七八九','0123456789'))
    def as_page(m):
        a,b=m.groups()
        return str(10*int(a or 1)+int(b or 0))
    t=re.sub(r'(\d?)十(\d?)',as_page,t)
    t=re.sub(r'^第?([1-7])章第?(\d+)页$',r'\1:\2',t)
    if chapter and t.isdigit():t=str(chapter)+':'+t
    m=re.fullmatch(r'([1-7])([NABCS]?):(\d+)',t)
    if not m:raise ValueError('请用分册:物理页，如 5N:39、5B:31。')
    ch,edition,num=m.groups()
    if chapter and int(ch)!=chapter:raise ValueError('章号与页码不一致。')
    if not edition and int(ch)>5:raise ValueError('第六、七章请指定旧版分册，如 6A:2。')
    key=ch+(edition or 'N')+':'+str(int(num))
    if key not in DATA['pages']:raise ValueError('未收录该页，请核对版本、分册及从 1 开始的物理页。')
    return key

def lesson(tag,student,follow,only,limit):
    linked=DATA['crosswalk'].get(tag,[])
    if tag in DATA['lessons']:linked=[tag]
    if not linked:
        print(tag,'' if student else DATA['pages'][tag],'未登记对应新版页。请按旧版原页核对。')
        return
    if tag not in DATA['lessons'] and not student:print('旧页',tag,DATA['pages'][tag],'新版联读',' '.join(linked))
    printed=set()
    for page in linked:
        d=DATA['lessons'][page]
        if student:
            if not only or not d['cards']:
                for q in d['quiz']:print(DATA['quiz'][q]['title'])
                print(page,d['prompt'])
            if only or follow:
                for k in d['cards'][:limit or 1]:print(render(k,DATA['cards'][k],True,True,True))
            continue
        print(page,DATA['docs'][page.split(':')[0]]['name'],DATA['pages'][page])
        print('自查',d['prompt'],'旧版同主题',d['old'] or '未列')
        for q in d['quiz']:print(render(q,DATA['quiz'][q]))
        for k in d['cards'][:limit]:
            if k not in printed:print(render(k,DATA['cards'][k],False,follow,only))
            printed.add(k)
        if d['exercises']:print('相关练习',' '.join(d['exercises']))
        if page in ('1N:15','1N:16','1N:17','1N:18','1N:19'):print('任务条件请核对当期通知和 references/assignments.md。')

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
            related_new=list(dict.fromkeys(n for t in entry['ref'].split(',') for n in DATA['crosswalk'].get(t,[])))
            if related_new:print('新版同主题',' '.join(related_new))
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
            if any((p/x).is_dir() for x in ('新版PPT','老版本PPT')):return p
def status(base):
    print('离线库', '  '.join(f'{k} {len(v)}' for k,v in DATA.items()))
    print('本机目录',base or '未连接，保留知识、页码、练习与计算能力。可用 --root 指定课程根目录。')
    if base:
        for k,x in DATA['docs'].items():
            p=base/x['folder']/x['name']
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
        if not student:s+=['出处　'+refs(v)]
    elif k[0]=='Q':
        s=[k+'　'+v['q']]
        if not student:
            s+= [f'{p} 分　{x}' for p,x in v['rubric']]+['原创练习　'+v['card']+'　'+refs(v)]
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
    if not base:raise ValueError('原页需本机资料。用 --root 指向含相应版本的课程目录。')
    f=base/x['folder']/x['name']
    if not f.is_file():raise ValueError('缺少同版原件 '+str(f))
    if hashlib.sha256(f.read_bytes()).hexdigest()!=x['sha256']:raise ValueError('原件版本已改变，请先核对文件与页码。')
    import pypdfium2 as pdf
    from PIL import Image
    out=Path(out)
    if out.suffix.lower()!='.png':raise ValueError('输出扩展名须为 .png')
    with pdf.PdfDocument(f) as doc:
        page=doc[int(n)-1]
        if d.endswith('N'):
            im=page.render(scale=1.5).to_pil().convert('RGB')
        else:im=max(page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_IMAGE]),key=lambda i:i.get_px_size()[0]).get_bitmap().to_pil().convert('RGB')
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as stream:im.save(stream,format='PNG')
        print(out.resolve())
def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['source-status','source-page','source-search','outline','search','symbols','get','questions','review','quiz','grade','notes','lesson'])
    p.add_argument('term',nargs='?',default='')
    p.add_argument('scores',nargs='*',type=float)
    p.add_argument('--chapter',type=int,choices=range(1,8))
    p.add_argument('--edition',choices=['latest','legacy','all'],default='all')
    p.add_argument('--section');p.add_argument('--root');p.add_argument('--out');p.add_argument('--limit',type=int)
    p.add_argument('--student',action='store_true');p.add_argument('--follow',action='store_true')
    p.add_argument('--follow-only',action='store_true');p.add_argument('--ocr',action='store_true')
    a=p.parse_args();m=a.mode;term=a.term.strip();key=term.upper();base=project(a.root)
    if a.student and (a.ocr or m=='grade'):p.error('学生模式不显示识别文本与评分。')
    if a.limit is not None and a.limit<=0:p.error('--limit 须为正。')
    if m in ('lesson','source-page'):
        tag=page_key(key,a.chapter)
        if not matches(tag,a.edition):p.error('分册与版本筛选不一致。')
        if m=='lesson':return lesson(tag,a.student,a.follow,a.follow_only,a.limit)
        if a.student and a.out and any(v['ref']==tag for v in DATA['quiz'].values()):p.error('原随堂题页面可能带选项标色。请改用学生自查或原创练习。')
        if a.student and a.out:p.error('原页可能含讲评。请用 lesson 或 questions 的 --student 模式。')
        if a.student:return print(tag,DATA['docs'][tag.split(':')[0]]['name'])
        return output_page(base,tag,a.out)
    if m=='notes':
        return note_guide(key,a.chapter,a.student,a.follow,a.follow_only,a.limit)
    if m=='symbols':
        for ch,names,desc,unit,cid in SYMBOLS:
            if a.chapter and a.chapter!=ch:continue
            if term and norm(term) not in [norm(x) for x in names.split()] and norm(term) not in norm(desc):continue
            print(ch,names,desc,unit,cid)
        return
    if m=='source-status':return status(base)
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
            if not matches(k,a.edition):continue
            r=score(term,t,body+' '+DATA['lessons'].get(k,{}).get('prompt',''))
            if r:found.append((r,k,t,body))
        for _,k,t,b in sorted(found,key=lambda x:-x[0])[:a.limit or 8]:
            print(k,'' if a.student else t,DATA['docs'][k.split(':')[0]]['name'])
            if b:print('文字层，公式需对图　' if k.split(':')[0].endswith('N') else '识别稿，公式需对图　',b.replace('\n',' ')[:350])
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
        if a.edition=='latest' and not v.get('latest'):continue
        if a.edition=='legacy' and not any(matches(x,'legacy') for x in v['ref'].split(',')):continue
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
        if m in ('search','outline') and not a.student:print(k,v.get('sec',''),t,'　',refs(v))
        else:print(render(k,v,a.student,a.follow,a.follow_only)+'\n')
    if not found:print('无匹配条目。可改用 source-search。')
if __name__=='__main__':
    try:run()
    except (ValueError,ImportError,OSError,sqlite3.Error) as e:sys.exit(str(e))
