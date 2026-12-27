"""按教学参数画曲线图与无答案底图。仅使用标准库，图号、情境和复算方法见 references/figures.md。"""
import argparse
import math
from pathlib import Path
from xml.sax.saxutils import escape
import calc
import simulate

INK, DIM, GRID = '#102f46', '#415e70', '#cfdfe6'
COLORS = ['#007b7a', '#cb491e', '#355aba']
DASH = ['', '15 8', '4 8']


def scan(low, high, n=150):
    return [low + (high-low)*i/n for i in range(n+1)]


def render(spec, student):
    key, name, xlabel, ylabel, xt, yt, curves, points, result, task = spec
    left, right, top, bottom = 105, 972, 153, 486
    if key == 'F2-02':
        left, right = 193, 526  # 附着圆横纵单位等长
    X = lambda x: left+(right-left)*(x-xt[0])/(xt[-1]-xt[0])
    Y = lambda y: bottom-(bottom-top)*(y-yt[0])/(yt[-1]-yt[0])
    state = '补图练习' if student else '计算图解'
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="620" viewBox="0 0 1040 620">',
             f'<title>{key} {escape(name)} · {state}</title>',
             '<rect width="1040" height="620" fill="white"/>',
             '<rect width="1040" height="75" fill="#062637"/>',
             '<rect y="562" width="1040" height="58" fill="#eef7f7"/>',
             '<g font-family="Arial, Microsoft YaHei, Noto Sans CJK SC, sans-serif">']
    def text(x, y, val, size=21, color=INK, anchor='start', bold=False):
        weight = 700 if bold else 400
        lines.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{escape(val)}</text>')
    def line(x, y, xx, yy, color=GRID, width=1.4, dash=''):
        attr = f' stroke-dasharray="{dash}"' if dash else ''
        lines.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{xx:.2f}" y2="{yy:.2f}" stroke="{color}" stroke-width="{width}"{attr}/>')
    text(40, 48, key, 25, '#8be1d2', bold=True)
    text(162, 50, name, 32, 'white', bold=True)
    text(996, 48, state, 22, '#b5e4e8', 'end')
    text(40, 119, ylabel, 22, DIM)
    for x in xt:
        line(X(x), top, X(x), bottom)
        text(X(x), bottom+29, f'{x:g}', 20, DIM, 'middle')
    for y in yt:
        line(left, Y(y), right, Y(y))
        text(left-15, Y(y)+7, f'{y:g}', 20, DIM, 'end')
    line(left, top, left, bottom, INK, 2)
    line(left, bottom, right, bottom, INK, 2)
    if yt[0] < 0 < yt[-1]:
        line(left, Y(0), right, Y(0), DIM, 1.8)
    text((left+right)/2, 547, xlabel, 22, DIM, 'middle')
    if not student:
        for i, (label, data) in enumerate(curves):
            if key == 'F2-02':
                xx, yy = 610, 208 + i*50
            else:
                xx, yy = 978 - 218*(len(curves)-i), 111
            line(xx, yy, xx+48, yy, COLORS[i], 4, DASH[i])
            text(xx+59, yy+7, label, 21, COLORS[i], bold=True)
            assert all(left-.01<=X(x)<=right+.01 and top-.01<=Y(y)<=bottom+.01 for x,y in data), key
            pts = ' '.join(f'{X(x):.2f},{Y(y):.2f}' for x,y in data)
            dash = f' stroke-dasharray="{DASH[i]}"' if DASH[i] else ''
            lines.append(f'<polyline points="{pts}" fill="none" stroke="{COLORS[i]}" stroke-width="4.4" stroke-linejoin="round" stroke-linecap="round"{dash}/>')
        for x,y,i in points:
            line(X(x),Y(y),X(x),bottom,DIM,1.7,'5 6')
            lines.append(f'<circle cx="{X(x):.2f}" cy="{Y(y):.2f}" r="7" fill="{COLORS[i]}" stroke="white" stroke-width="2.2"/>')
        if key == 'F2-02':
            for i, title in enumerate(['纵向需求    1.92 kN','侧向需求    2.70 kN','侧向上限    2.56 kN']):
                text(610, 293+i*52, title, 24, (INK,COLORS[1],COLORS[0])[i], bold=True)
        if key == 'F4-02':
            line(552,217,X(points[0][0])-5,Y(.5)-8,COLORS[1],2)
            lines.append('<rect x="228" y="184" width="333" height="54" rx="8" fill="#fff2e8" stroke="#edc1aa"/>')
            text(249,220,'后轴先达极限   z = 0.4762',24,COLORS[1],bold=True)
        text(40, 600, result, 23, '#07535b', bold=True)
    else:
        if key == 'F2-02':
            for i, title in enumerate(['合力上限','侧向上限','纵向上限']):
                text(616, 228+i*75, title, 22, DIM)
                line(730, 232+i*75, 950, 232+i*75, DIM)
        text(40, 600, task, 23, INK)
    return '\n'.join(lines+['</g></svg>',''])


def curves():
    def series(name, xs, fn):
        return name, [(x,fn(x)) for x in xs]
    def const(name, a, b, v):
        return name, [(a,v),(b,v)]
    x = scan(0,120,240)
    yield ('F2-01','纵向滑动率与车轮角速度','车轮角速度 ω / (rad/s)','纵向滑动率 Sx / %',
           list(range(0,121,20)),[-100,-75,-50,-25,0,25,50],
           [series('有符号滑动率',x,lambda w:calc.slip(18,w,.30)['percent'])],
           [(48,-20,0),(60,0,0),(75,20,0)],
           '轮速为 48、60、75 rad/s 时，依次为制动滑移、纯滚动和驱动滑转。',
           '车速 18 m/s，半径 0.30 m。标出纯滚动点，并补全两侧曲线。')
    x = scan(0,math.pi/2)
    yield ('F2-02','制动转弯时的附着圆','纵向力幅值 / kN','侧向力幅值 / kN',
           [0,.8,1.6,2.4,3.2],[0,.8,1.6,2.4,3.2],
           [('附着边界',[(3.2*math.cos(q),3.2*math.sin(q)) for q in x])],
           [(1.92,2.56,0),(1.92,2.70,1)],
           '需求点落在圆外。若保持侧向力 2.70 kN，制动力最多约为 1.718 kN。',
           '轮荷 4 kN，μ = 0.8。标出需求点 (1.92, 2.70) 并判断能否同时满足。')
    x = [0,.03]
    C = 900*180/math.pi/1000
    yield ('F2-03','单胎与整轴的侧偏刚度','侧偏角幅值 / rad','侧向力幅值 / kN',
           scan(0,.03,6),scan(0,3.5,7),
           [series('单胎',x,lambda v:v*C),series('整轴',x,lambda v:2*v*C)],
           [(.02,.02*C,0),(.02,.04*C,1)],
           '单胎 900 N/° 换算为 51.57 kN/rad。两胎在 0.02 rad 时合计约 2.063 kN。',
           '单胎斜率幅值为 900 N/°。在线性区画出单胎和两只相同轮胎的力。')
    x=scan(0,40)
    def drive(u):
        return calc.drive(1500,u,.012,.6,1.2,120,8,.9,.30)
    yield ('F3-01','平路匀速行驶的功率需求','车速 u / (m/s)','所需机械功率 / kW',
           scan(0,40,8),scan(0,35,7),
           [series('轮端',x,lambda u:drive(u)['wheel_need_kW']),
            series('驱动源',x,lambda u:drive(u)['source_need_kW'])],
           [(20,6.4116,0),(20,7.124,1)],
           '20 m/s 时滚阻 176.58 N、风阻 144 N，驱动源功率 7.124 kW，未计附件。',
           '按 Q3-02 的参数补出两条功率曲线，在 72 km/h 处读数。')
    x=scan(4,8)
    lo,hi=[calc.gearing(6000,.287,120,2672.9,127.3,.92)[k] for k in ('min_ratio','max_ratio')]
    yield ('F3-02','单挡速比与两项必要条件','总传动比 i','可提供量 / 目标量',
           scan(4,8,8),scan(.5,1.5,10),
           [series('车速比值',x,lambda i:hi/i),series('轮力比值',x,lambda i:i/lo),const('达标线',4,8,1)],
           [(hi,1,0),(lo,1,1)],
           '车速要求 i ≤ 5.410，爬坡要求 i ≥ 6.550。没有同时满足两项的单挡速比。',
           '按 Q3-04 的参数归一化两项能力。标出各自满足条件的速比范围。')
    yield ('F3-03','回收电量与百公里能耗','电池端回充量 / kWh','净能耗 / (kWh/100 km)',
           scan(0,6,6),scan(12,22,5),
           [series('净能耗',[0,6],lambda q:calc.energy(16,q,1,80)['kWh_100km'])],[(3,17.5,0)],
           '回充 3 kWh 时净支出为 14 kWh，折合 17.5 kWh/100 km。回充只减一次。',
           '80 km 行程内，驱动支出 16 kWh、附件支出 1 kWh。画出回充的影响。')
    def brake(z):
        return calc.brake(1.2,1.6,.56,.65,.50,z)
    yield ('F4-01','制动过程中的动态轴荷','制动强度 z','轴荷 / kN',
           scan(0,1,5),scan(0,12,6),
           [series('前轴',[0,1],lambda z:15*brake(z)['front_load_fraction']),
            series('后轴',[0,1],lambda z:15*brake(z)['rear_load_fraction'])],
           [(.5,15*brake(.5)[k],i) for i,k in enumerate(('front_load_fraction','rear_load_fraction'))],
           'z = 0.5 时前轴 10.071 kN、后轴 4.929 kN，两轴之和为 15 kN。',
           '沿用 Q4-01 的几何与车重，忽略阻力。补出两轴轮荷并核对总和。')
    x=scan(0,.7,280)
    yield ('F4-02','固定分配下，哪一轴先到附着极限','制动强度 z','所需附着系数',
           scan(0,.7,7),scan(0,.9,9),
           [series('前轴需求',x,lambda z:brake(z)['front_need']),
            series('后轴需求',x,lambda z:brake(z)['rear_need']),const('路面供给',0,.7,.5)],
           [(brake(.5)['z_limit'],.5,1),(.5,brake(.5)['front_need'],0),(.5,brake(.5)['rear_need'],1)],
           '后轴先触线，临界强度 z ≈ 0.4762。超过临界点的曲线仅表示理论需求。',
           '从 Q4-02 求前后轴需求，画出 μ = 0.50 的水平线并找出首个交点。')
    def speed(t):
        d=max(0,t-.9)
        return 20-10*d**2 if d<=.4 else max(0,18.4-8*(d-.4))
    yield ('F4-03','发现危险到停车的速度历程','从发现危险起的时间 t / s','车速 u / (m/s)',
           scan(0,4,8),scan(0,24,6),
           [series('车速',scan(0,4,400),speed)],[(t,speed(t),0) for t in (.8,.9,1.3,3.6)],
           '按踏板前行驶 16 m。线性建压积分得制动距离 30.947 m，全程 46.947 m。',
           '根据 Q4-03 画出反应、空行程、线性建压和稳定制动四段速度。')
    _,rows,report=simulate.simulate('yaw',simulate.DEFAULTS['yaw'])
    K=report['theory']['K_s2_m2']
    cases=[('K > 0',K),('K = 0',0),('K < 0',-.0005)]
    x=scan(0,32,256)
    yield ('F5-01','三种转向特性的稳态横摆增益','车速 u / (m/s)','横摆增益 / s⁻¹',
           scan(0,32,8),scan(0,25,5),
           [series(label,x,lambda u:u/2.8/(1+k*u*u)) for label,k in cases],
           [(20,20/2.8/(1+k*400),i) for i,(_,k) in enumerate(cases)],
           '轴距和车速相同，稳定线性区内 K 越小，稳态横摆角速度增益越大。',
           'L = 2.8 m，K 分别取 0.00095663、0、−0.0005 s²/m²。比较 20 m/s 处的增益。')
    yield ('F5-02','相同前轮转角下的稳态半径','车速 u / (m/s)','转弯半径 R / m',
           scan(0,32,8),scan(0,300,6),
           [series(label,x,lambda u:140*(1+k*u*u)) for label,k in cases],
           [(20,140*(1+k*400),i) for i,(_,k) in enumerate(cases)],
           '前轮角为 0.02 rad，20 m/s 时三个半径依次为 193.57、140、112 m。',
           '沿用 F5-01 的三种工况，固定前轮角 0.02 rad，补出 R 随车速的变化。')
    r=report['theory']['r_rad_s']
    peak=max(rows,key=lambda row:row[2])
    yield ('F5-03','前轮转角阶跃与横摆响应','时间 t / s','横摆角速度 / (rad/s)',
           scan(0,1.5,6),scan(0,.12,6),
           [('数值解',[(v[0],v[2]) for v in rows if v[0]<=1.5]),const('解析稳态',0,1.5,r)],
           [(peak[0],peak[2],0)],
           f'峰值出现在 {peak[0]:.3f} s，超调约 {report["overshoot_pct"]:.2f}%。解析稳态为 {r:.6f} rad/s。',
           '取 yaw 默认实验的前 1.5 s，标出稳态线和第一个峰值。')
    yield ('F6-01','单轴内外轮荷与侧倾力矩','该轴承担的弹性侧倾力矩 / (kN·m)','轮荷 / kN',
           scan(0,4,8),scan(0,7,7),
           [series('外侧轮',[0,4],lambda M:4+M/1.6),
            series('内侧轮',[0,4],lambda M:4-M/1.6)],
           [(2.4,5.5,0),(2.4,2.5,1)],
           '2.4 kN·m 时单侧转移 1.5 kN，左右差为 3.0 kN。该轴 LTR = 0.375。',
           '轴荷 8 kN，静态左右均分，轮距 1.6 m。补出两轮轮荷。')
    x=scan(20,100)
    yield ('F6-02','改变前轴侧倾角刚度的影响','前轴侧倾角刚度 / (kN·m/rad)','分担的弹性力矩 / (kN·m)',
           scan(20,100,8),scan(0,3,6),
           [series('前轴',x,lambda k:calc.bar(k*1000,40000,4000,1.6,1.6)['front_moment_Nm']/1000),
            series('后轴',x,lambda k:calc.bar(k*1000,40000,4000,1.6,1.6)['rear_moment_Nm']/1000)],
           [(40,2,0),(60,2.4,0),(60,1.6,1)],
           '前轴角刚度从 40 增至 60 kN·m/rad 时，侧倾角减小，前轴分担量增大。',
           '总弹性矩 4 kN·m，后轴角刚度 40 kN·m/rad。画出分担曲线。')
    yield ('F6-03','水平路面上的侧滑与离地门槛','侧向加速度幅值 / g','载荷转移率幅值 LTR',
           scan(0,1,10),scan(0,1,5),
           [series('可达区间',[0,.7],lambda a:calc.roll(1.6,.8,a*9.81,.7)['LTR_demand']),
            ('几何外推',[(.7,.7),(1,1)]),('侧滑门槛',[(.7,0),(.7,1)])],
           [(.5,.5,0),(.7,.7,1),(1,1,1)],
           '侧滑门槛 0.70 g 先到。1.00 g 是无侧滑时的刚体离地门槛。',
           '按 Q6-04，标出侧滑与离地门槛，区分可达区间和模型外推。')
    x=scan(20,80)
    def high(m):
        return calc.ride(300,m,18000,180000)['f2_Hz']
    yield ('F7-01','非簧载质量与高阶主频率','非簧载质量 / kg','高阶主频率 / Hz',
           scan(20,80,6),scan(6,16,5),
           [series('高阶主频率',x,high)],[(m,high(m),0) for m in (40,60)],
           '非簧载质量从 40 kg 增至 60 kg，高阶主频率从 11.204 Hz 降至 9.150 Hz。',
           '取 Q7-02 的无阻尼模型，改变车轮质量。标出 40、60 kg 的主频率。')
    x=scan(0,18,540)
    yield ('F7-02','简谐路面下的车身加速度响应','路面激励频率 / Hz','车身加速度峰值 / (m/s²)',
           scan(0,18,9),scan(0,.7,7),
           [series(f'c = {c}',x,lambda f:calc.response(300,40,18000,180000,c,f,.001)['acc_m_s2'])
            for c in (900,1500,2500)],[],
           '固定路面位移峰值 1 mm，阻尼单位 N·s/m。不同频段的变化方向并不相同。',
           '沿用 Q7-02，路面位移峰值 1 mm。阻尼分别取 900、1500、2500 N·s/m。')
    _,rows,report=simulate.simulate('bump',simulate.DEFAULTS['bump'])
    peak=max(rows,key=lambda row:abs(row[2]))
    yield ('F7-03','通过单凸包的车身垂向加速度','时间 t / s','车身垂向加速度 / (m/s²)',
           scan(0,1.2,6),scan(-3,3,6),
           [('加速度',[(v[0],v[2]) for v in rows if v[0]<=1.2])],[(peak[0],peak[2],0)],
           f'图示前 1.2 s。完整 3 s 记录的均方根为 {report["acc_rms"]:.5f} m/s²，不能用峰值代替。',
           '取 bump 默认实验的前 1.2 s，标出绝对峰值并观察离开凸包后的振动。')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True,help='新建或空目录')
    ap.add_argument('--student',action='store_true',help='只输出没有解析的补图题')
    ap.add_argument('--id',help='只输出一组，例如 F4-02')
    opts=ap.parse_args()
    specs=[s for s in curves() if not opts.id or s[0]==opts.id]
    if not specs:
        ap.error('未知图号')
    if opts.out.exists() and (not opts.out.is_dir() or any(opts.out.iterdir())):
        ap.error('为保留已有文件，请换新目录')
    for student in ([True] if opts.student else [False,True]):
        folder=opts.out/('exam' if student else 'figures')
        folder.mkdir(parents=True,exist_ok=True)
        for spec in specs:
            (folder/(spec[0]+'.svg')).write_text(render(spec,student),encoding='utf8',newline='\n')
    print('图组',len(specs),'仅底图' if opts.student else '底图与解析','已写入',opts.out)


if __name__ == '__main__':
    main()
