"""在同一车速网格作轮力、轮端功率、动力因数三图。支持外特性离散点或恒转矩/恒功率电机。"""
import argparse
import csv
import json
import math
from pathlib import Path
from calc import reserve, evpoint, check

COMMON = dict(mass_kg=1500, radius_m=.30, rolling=.012, grade=0., cda_m2=.62,
              rho=1.225, efficiency=.90, g=9.81)
EXAMPLES = {
    'ice': dict(**COMMON, ratios=[13, 8.1, 5.6, 4.1, 3.2],
                map_rpm_Nm=[[1000,110],[1800,145],[2800,164],[3500,160],[4500,145],[5500,114]]),
    'ev': dict(**COMMON, ratios=[8], motor_Nm_rpm=[190,3000,9000])
}
COLORS=['#006f70','#4264b6','#985598','#a86400','#007cab','#586638','#425466','#815339']
INK='#102f46'
RED='#ca3e26'


def validate(cfg):
    check(isinstance(cfg,dict),'请提供车辆参数对象。')
    mode='ice' if 'map_rpm_Nm' in cfg else 'ev'
    check(set(cfg)==set(EXAMPLES[mode]),'检查 JSON 的车辆参数名。')
    num=lambda v:type(v) in (int,float) and math.isfinite(v)
    valid=lambda v:num(v) and v>0
    check(all(num(cfg[k]) for k in COMMON),'车辆参数必须是有限数值。')
    check(all(valid(cfg[k]) for k in ('mass_kg','radius_m','rho','efficiency','g')) and
          cfg['efficiency']<=1 and min(cfg['rolling'],cfg['cda_m2'])>=0,'检查车重、风阻、滚阻和传动效率。')
    ratios=cfg['ratios']
    check(isinstance(ratios,list) and 1<=len(ratios)<=8 and all(map(valid,ratios)) and
          all(a>b for a,b in zip(ratios,ratios[1:])),'按从大到小给 1 至 8 个正的总速比。')
    if mode=='ev':
        motor=cfg['motor_Nm_rpm']
        check(isinstance(motor,list) and len(motor)==3 and all(map(valid,motor)) and
              motor[1]<=motor[2],'输入正的平台转矩、基速和最高转速。')
    else:
        curve=cfg['map_rpm_Nm']
        check(isinstance(curve,list) and len(curve)>=2 and all(
            isinstance(p,list) and len(p)==2 and valid(p[0]) and num(p[1]) and p[1]>=0 for p in curve)
            and all(a[0]<b[0] for a,b in zip(curve,curve[1:])),'外特性至少两点，正转速严格递增，转矩非负。')
    return mode


def sample(cfg):
    mode=validate(cfg)
    r=cfg['radius_m']
    G=cfg['mass_kg']*cfg['g']
    ratio=cfg['ratios']
    eta=cfg['efficiency']
    psi=(cfg['rolling']+cfg['grade'])/math.hypot(1,cfg['grade'])
    def point(gear,U,T):
        F=T*gear*eta/r
        air=.5*cfg['rho']*cfg['cda_m2']*(U/3.6)**2
        return reserve(U,F,air,G,psi,eta,g=cfg['g'])
    result=[]
    for j,i in enumerate(ratio,1):
        if mode=='ev':
            t,base,high=cfg['motor_Nm_rpm']
            rpm=[high*k/240 for k in range(241)]+[base]
            def torque(n):
                return evpoint(.377*r*n/i,i,r,eta,t,base,high,0)['torque_Nm']
        else:
            curve=cfg['map_rpm_Nm']
            rpm=[a[0]+(b[0]-a[0])*k/40 for a,b in zip(curve,curve[1:]) for k in range(40)]+[curve[-1][0]]
            def torque(n):
                for (n0,t0),(n1,t1) in zip(curve,curve[1:]):
                    if n<=n1:return t0+(t1-t0)*(n-n0)/(n1-n0)
                raise ValueError('超过输入的转速范围。')
        def row(n):
            u=.377*r*n/i
            tq=torque(n)
            vals=point(i,u,tq)
            return dict(gear=j,ratio=i,rpm=n,speed_kmh=u,torque_Nm=tq,force_N=tq*i*eta/r,
                        **{k:v for k,v in vals.items() if k!='ax_m_s2'})
        data=[row(n) for n in sorted(set(rpm))]
        # 对扫描发现的异号区间补根。平衡点还须检验换挡路径和附着。
        roots=[]
        for l,h in zip(data,data[1:]):
            f0=l['force_margin_N']
            if f0*h['force_margin_N']>=0:continue
            a,b=l['rpm'],h['rpm']
            for _ in range(42):
                c=(a+b)/2
                if row(c)['force_margin_N']*f0>0:a=c
                else:b=c
            roots.append(row((a+b)/2))
        result.append(sorted(data+roots,key=lambda x:x['rpm']))
    top=max(s[-1]['speed_kmh'] for s in result)
    road=[]
    for k in range(301):
        u=top*k/300
        v=point(1,u,0)
        road.append(dict(speed_kmh=u,total_resistance_N=v['total_resistance_N'],
                         wheel_need_kW=v['wheel_need_kW'],psi=psi))
    return result,road


def ticks(low,high,count):
    low=min(0,low)
    high=max(0,high)
    step=(high-low)/count or 1
    scale=10**math.floor(math.log10(step))
    step=next(a for a in (1,1.5,2,2.5,3,4,5,6,8,10) if a*scale>=step)*scale
    return [step*k for k in range(math.floor(low/step),math.ceil(high/step)+1)]


def diagram(cfg,student=False):
    sets,road=sample(cfg)
    title='多挡燃油车' if 'map_rpm_Nm' in cfg else '纯电动车'
    kind='作图练习' if student else '三图对照'
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="1260" viewBox="0 0 1040 1260">',
         f'<title>{title} · {kind}</title>', '<rect width="1040" height="1260" fill="#ffffff"/>',
         '<rect width="1040" height="86" fill="#072938"/>',
         '<g font-family="Arial, Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
    def label(x,y,s,sz=21,color=INK,align='start',weight=400):
        svg.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{align}" fill="{color}" font-size="{sz}" font-weight="{weight}">{s}</text>')
    def line(x,y,x1,y1,stroke='#d6e2e7',w=1.5,dash=''):
        extra=f' stroke-dasharray="{dash}"' if dash else ''
        svg.append(f'<path d="M{x:.2f} {y:.2f} L{x1:.2f} {y1:.2f}" fill="none" stroke="{stroke}" stroke-width="{w}"{extra}/>')
    label(43,55,title+' · '+kind,34,'white',weight=700)
    label(994,53,'教学参数   /   同一车辆、同一工况',21,'#a4e4db','end')
    for j,s in enumerate(sets):
        x=62+j*97
        line(x,123,x+29,123,COLORS[j],5)
        label(x+39,131,f'{j+1} 挡',19,COLORS[j],weight=700)
    line(848,123,892,123,RED,4,'10 5')
    label(902,131,'道路需求',20,RED)
    left,right=107,979
    tx=ticks(0,road[-1]['speed_kmh'],9)
    X=lambda u:left+(right-left)*u/tx[-1]
    panels=[('01   驱动力与行驶阻力','force_N','total_resistance_N',1000,'力 / kN'),
            ('02   轮端功率平衡','wheel_supply_kW','wheel_need_kW',1,'功率 / kW'),
            ('03   动力因数与道路阻力系数','D','psi',1,'D 与 ψ（无量纲）')]
    for index,(name,var,req,div,unit) in enumerate(panels):
        y0=210+index*340
        y1=y0+235
        vals=[t[var]/div for s in sets for t in s]+[t[req]/div for t in road]
        ty=ticks(min(vals),max(vals),6)
        Y=lambda v:y1-(v-ty[0])*(y1-y0)/(ty[-1]-ty[0])
        label(44,y0-24,name,25,INK,weight=700)
        label(right,y0-24,unit,22,INK,'end')
        for v in ty:
            line(left,Y(v),right,Y(v))
            label(left-13,Y(v)+7,f'{v:g}',19,INK,'end')
        for u in tx:
            line(X(u),y0,X(u),y1)
            label(X(u),y1+27,f'{u:g}',19,INK,'middle')
        line(left,y0,left,y1,INK,2)
        line(left,Y(0),right,Y(0),INK,2)
        if student:continue
        def plot(seq,k,color,dash=''):
            xy=' '.join(f'{X(t["speed_kmh"]):.2f},{Y(t[k]/div):.2f}' for t in seq)
            extra=' stroke-dasharray="10 6"' if dash else ''
            svg.append(f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round"{extra}/>')
        plot(road,req,RED,'dash')
        for j,s in enumerate(sets):
            plot(s,var,COLORS[j])
            for t in s:
                if abs(t['force_margin_N'])<1e-6 and t['speed_kmh']>0:
                    svg.append(f'<circle cx="{X(t["speed_kmh"]):.2f}" cy="{Y(t[var]/div):.2f}" r="6" stroke="white" stroke-width="2" fill="{INK}"/>')
    points=[t['speed_kmh'] for line_data in sets for t in line_data if t['speed_kmh']>0 and abs(t['force_margin_N'])<1e-6]
    if not student:
        if points:
            caption=f'最高平衡车速 {max(points):.2f} km/h'
        else:
            caption=f'转速对应上界 {road[-1]["speed_kmh"]:.2f} km/h'
        label(605,186,caption,20,'#14645f','middle',700)
    label(533,1191,'车速 U / (km/h)',23,INK,'middle')
    label(533,1235,'逐挡标出有效转速区间，画道路需求，判断平衡点与转速边界。' if student else
          '实线止于有效转速边界。正车速时，三图同一挡的平衡点应在同一车速。',21,'#14645f','middle')
    return '\n'.join(svg+['</g></svg>',''])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    src=p.add_mutually_exclusive_group()
    src.add_argument('--example',choices=EXAMPLES,default='ice')
    src.add_argument('--config',type=Path,help='按示例 vehicle.json 自定义参数')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--student',action='store_true',help='仅生成底图和题给参数')
    a=p.parse_args()
    cfg=json.loads(a.config.read_text('utf-8-sig')) if a.config else EXAMPLES[a.example]
    sets,_=sample(cfg)
    out=a.out
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        p.error('请使用新目录或空目录。')
    out.mkdir(parents=True,exist_ok=True)
    def write(name,text):
        (out/name).write_text(text,encoding='utf8',newline='\n')
    write('vehicle.json',json.dumps(cfg,ensure_ascii=False,indent=2)+'\n')
    write('blank.svg',diagram(cfg,True))
    if not a.student:
        write('balance.svg',diagram(cfg))
        with (out/'points.csv').open('x',encoding='utf-8-sig',newline='') as f:
            csvfile=csv.DictWriter(f,fieldnames=list(sets[0][0]))
            csvfile.writeheader()
            for data in sets:csvfile.writerows(data)
        for s in sets:
            zeros=[round(t['speed_kmh'],4) for t in s if abs(t['force_margin_N'])<1e-6 and t['speed_kmh']>0]
            print(s[0]['gear'],'挡，理论车速区间 km/h', round(s[0]['speed_kmh'],3),
                  round(s[-1]['speed_kmh'],3),'平衡点 km/h',zeros,'末端余量 N',round(s[-1]['force_margin_N'],3))
    print('已导出',out)


if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,OSError,ArithmeticError) as ex:raise SystemExit(str(ex))
