"""新版五章的教学图、补图底版和复算数据。仅依赖标准库。"""
import argparse,csv,io,math,sys
from pathlib import Path
from xml.sax.saxutils import escape
from calc import heading,economy,trailer,drop
from simulate import simulate,DEFAULTS

INK='#14354b';DIM='#486476';BLUE='#295db0';TEAL='#00756e';RED='#bd421e';RULE='#d6e3eb'
TOPICS={
 1:('1N · 11','车头方向与地速方向','以东为零，逆时针为正。车头方位 30°，地速方向 50°，地速 20 m/s。'),
 2:('2N · 40','下抛试验中的同向峰值','质量 40 kg。首峰为 8 mm，两周后为 2 mm，历时 0.20 s。保持接地，线性欠阻尼。'),
 3:('3N · 49','同一里程，慢开一定省电吗？','平路匀速。滚阻 150 N，CdA 为 0.60 m²，总效率 0.90。电池侧附件取 0 与 1.5 kW。'),
 4:('4N · 43','全挂列车的辕杆力','牵引车和挂车各重 80、40 kN，牵引车制动力为 40 kN。水平制动，忽略其他阻力。'),
 5:('5N · 32–33','首次到达、首峰与稳态','前轮转角阶跃 0.02 rad，车速 20 m/s。以稳态横摆角速度为 100%，零初态。')}
class Figure:
    def __init__(self,ch,blank):
        ref,title,context=TOPICS[ch]
        self.s=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="620" viewBox="0 0 1000 620">',
                f'<title>{escape(title)}</title><desc>{escape(context)}</desc>',
                '<rect width="1000" height="620" fill="white"/>',
                '<g font-family="Microsoft YaHei, Noto Sans CJK SC, sans-serif">',
                f'<rect x="44" y="34" width="6" height="32" rx="3" fill="{TEAL}"/>']
        self.text(66,61,title,29,INK,'start',700)
        self.text(954,58,ref+('   /   补图' if blank else '   /   解析'),19,TEAL,'end',700)
        self.text(46,103,context,19,DIM)
    def text(self,x,y,t,size=17,color=INK,anchor='start',weight=400):
        self.s.append(f'<text x="{x:.2f}" y="{y:.2f}" text-anchor="{anchor}" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(str(t))}</text>')
    def line(self,x,y,xx,yy,color=RULE,w=1,dash=''):
        d=f' stroke-dasharray="{dash}"' if dash else ''
        self.s.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{xx:.2f}" y2="{yy:.2f}" stroke="{color}" stroke-width="{w}"{d}/>')
    def arrow(self,x,y,xx,yy,color):
        self.line(x,y,xx,yy,color,3.8)
        a=math.atan2(yy-y,xx-x)
        for d in (-.46,.46):self.line(xx,yy,xx-14*math.cos(a+d),yy-14*math.sin(a+d),color,3.8)
    def axes(self,xs,ys,xt,yt):
        self.X=lambda v:100+(v-xs[0])*832/(xs[-1]-xs[0])
        self.Y=lambda v:466-(v-ys[0])*282/(ys[-1]-ys[0])
        self.text(48,149,yt,18,INK,'start',700)
        for i in xs:
            x=self.X(i);self.line(x,184,x,466);self.text(x,493,f'{i:g}',16,DIM,'middle')
        for j in ys:
            y=self.Y(j);self.line(100,y,932,y,INK if not j else RULE,1.5 if not j else 1)
            self.text(82,y+6,f'{j:g}',16,DIM,'end')
        self.line(100,184,100,466,INK,1.5)
        self.text(516,527,xt,18,INK,'middle')
    def curve(self,rows,c,color=TEAL,dash=''):
        d=f' stroke-dasharray="{dash}"' if dash else ''
        pts=' '.join(f'{self.X(p[0]):.2f},{self.Y(p[c]):.2f}' for p in rows)
        self.s.append(f'<polyline fill="none" stroke="{color}" stroke-linejoin="round" stroke-width="3.5"{d} points="{pts}"/>')
    def dot(self,x,y,color=RED):
        self.s.append(f'<circle cx="{self.X(x):.2f}" cy="{self.Y(y):.2f}" r="6" stroke="white" stroke-width="2" fill="{color}"/>')
    def legend(self,x,label,color,dash=''):
        self.line(x,143,x+38,143,color,3.5,dash);self.text(x+47,149,label,17,color)
    def finish(self,caption):
        self.s.append('<rect x="44" y="551" width="912" height="48" rx="8" fill="#ecf5f7"/>')
        self.text(63,582,caption,18,INK)
        return '\n'.join(self.s+['</g></svg>',''])

def draw(ch,blank=False):
    f=Figure(ch,blank)
    if ch==1:
        d=heading(20,30,50)
        fields=list(d);rows=[list(d.values())]
        x,y=84,495
        def end(r,a):return (x+18*r*math.cos(math.radians(a)),y-18*r*math.sin(math.radians(a)))
        f.line(x,148,x,y,INK,2);f.line(x,y,512,y,INK,2)
        f.text(61,149,'北');f.text(497,522,'东');f.text(57,515,'O')
        X,Y=end(20,50);a,b=end(23,30)
        f.line(x,y,a,b,BLUE,2,'9 5')
        f.text(a-9,b-12,'前向',17,BLUE)
        f.arrow(x,y,X,Y,INK);f.text(X-30,Y-16,'地速 V',18,INK,'middle',700)
        f.line(548,161,548,493,RULE,2)
        if not blank:
            ax,ay=end(6,30);bx,by=end(6,50)
            f.s.append(f'<path d="M{ax:.2f} {ay:.2f} A108 108 0 0 0 {bx:.2f} {by:.2f}" fill="none" stroke="{BLUE}" stroke-width="2"/>')
            f.text(185,418,'β',21,BLUE,'middle',700)
            u,v=end(d['u_m_s'],30)
            f.arrow(x,y,u,v,TEAL);f.arrow(u,v,X,Y,RED)
            f.text(252,431,'u',22,TEAL,'middle',700);f.text(390,264,'v',22,RED,'middle',700)
            msg=['β = χ − ψ = 20°',f"u = V cos β = {d['u_m_s']:.2f} m/s",
                 f"v = V sin β = {d['v_m_s']:.2f} m/s",f"东向速度  {d['Xdot_m_s']:.2f} m/s",f"北向速度  {d['Ydot_m_s']:.2f} m/s"]
        else:msg=['标出质心侧偏角 β。','作车体前向分量 u。','作车体左向分量 v。','求东向和北向速度。','用速度模长核对。']
        for j,t in enumerate(msg):f.text(587,212+55*j,t,20,(INK,TEAL,RED,INK,INK)[j])
        foot='在车体坐标中分解地速，再转回地面。两套正交坐标下的速度大小应相同。'
    if ch==2:
        q=drop(40,8,2,.2,2);s=q['sigma_s_inv'];w=q['wd_rad_s']
        def sample(t):
            a=8*math.exp(-s*t)
            return t,a*(math.cos(w*t)+s/w*math.sin(w*t)),a
        rows=[sample(i/2000) for i in range(501)]
        fields=['time_s','displacement_mm','positive_peak_trend_mm']
        f.axes([i*.05 for i in range(6)],range(-8,11,2),'时间 / s','相对平衡点的位移 / mm')
        if not blank:
            f.legend(554,'自由振动',TEAL);f.legend(737,'同向峰衰减线',BLUE,'9 6')
            f.curve(rows,2,BLUE,'9 6');f.curve(rows,1)
            for t,a in [(0,8),(.1,4),(.2,2)]:
                f.dot(t,a);f.text(f.X(t)+9,f.Y(a)-10,f'{a} mm',17,RED)
        foot=('标出三个相邻正峰及两个谷值，画出自由振动曲线与同向正峰的衰减趋势。' if blank else
              f"同向峰值每周减半。由两周总时长得到 σ = {s:.3f} s⁻¹，c = {q['c_Ns_m']:.2f} N·s/m。")
    if ch==3:
        def sample(u):
            a,b=(economy(u,150,.6,.9,p) for p in (0,1.5))
            return u,a['total_Wh_km'],b['total_Wh_km'],b['battery_kW']
        q=economy(15,150,.6,.9,1.5);low=q['interior_min_kmh']
        rows=[sample(u) for u in sorted([10+i/4 for i in range(321)]+[low])]
        fields=['km_h','no_aux_Wh_km','with_aux_Wh_km','with_aux_kW']
        f.axes(range(10,91,10),range(0,226,45),'车速 / (km/h)','电池侧电耗 / (Wh/km)')
        if not blank:
            f.legend(530,'附件 1.5 kW',TEAL);f.legend(742,'无附件',BLUE,'10 7')
            f.curve(rows,1,BLUE,'10 7');f.curve(rows,2)
            for u,label in ((15,'15 km/h'),(low,f'最小值  {low:.2f} km/h')):
                v=sample(u)[2];f.dot(u,v);f.text(f.X(u)+11,f.Y(v)-14,label,17,RED)
        foot=('分别作出两种工况的电耗曲线，比较 15 与 45 km/h，并标出可行区间内的最低点。' if blank else
              f"有附件时，比较 15 和 45 km/h 两个匀速工况，每公里电耗由 {sample(15)[2]:.2f} 降至 {sample(45)[2]:.2f} Wh。")
    if ch==4:
        fields=['trailer_brake_kN','compression_kN','common_z']
        rows=[]
        for i in range(97):
            a=8+i/4;d=trailer(80,40,40,a);rows.append((a,d['compression_kN'],d['z']))
        f.axes(range(8,33,4),range(-10,11,5),'挂车自身制动力 / kN','辕杆力 / kN，压为正')
        if not blank:
            f.curve(rows,1)
            for j,label in ((16,'受压  +5.33'),(48,'零杆力'),(80,'受拉  −5.33')):
                a,h,_=rows[j];f.dot(a,h);f.text(f.X(a)+12,f.Y(h)-12,label,17,RED)
        foot=('标出挂车制动力为 12、20、28 kN 的三个工况，判断受力方向并连线。' if blank else
              '两车自身制动强度相等时，挂车制动力为 20 kN。再提高挂车制动力，辕杆开始受拉。')
    if ch==5:
        _,raw,q=simulate('yaw',DEFAULTS['yaw']);r=q['theory']['r_rad_s']
        fields=['time_s','relative_yaw_pct','yaw_rad_s']
        rows=[(t,100*y/r,y) for t,_,y,_ in raw if t<=1.2000001]
        f.axes([i/5 for i in range(7)],range(0,121,20),'时间 / s','横摆角速度 / 稳态值  (%)')
        if not blank:
            f.line(100,f.Y(100),932,f.Y(100),BLUE,2,'9 5');f.curve(rows,1)
            for t,ratio in [(q['first_reach_s'],100),(q['first_peak_s'],q['first_peak_pct'])]:
                f.line(f.X(t),f.Y(ratio),f.X(t),466,RED,1.5,'6 5');f.dot(t,ratio)
                f.text(f.X(t)+10,395,f'{t:.3f} s',16,RED)
            f.legend(553,'阶跃响应',TEAL);f.legend(744,'解析稳态',BLUE,'9 5')
        foot=('按 simulate.py yaw 默认参数补图，标首达和首峰。求首峰与稳态之比及相对超出量。' if blank else
              f"采样间隔 2 ms。首峰为稳态的 {q['first_peak_pct']:.2f}%，相对超出 {q['first_excess_pct']:.2f}%。首达时间用线性插值。")
    return f.finish(foot),fields,rows

def write(folder,chapters,student):
    results={}
    for ch in chapters:
        results[folder/f'N{ch}-blank.svg']=draw(ch,True)[0]
        if student:continue
        chart,fields,rows=draw(ch)
        results[folder/f'N{ch}.svg']=chart
        stream=io.StringIO();w=csv.writer(stream,lineterminator='\n')
        w.writerow(fields);w.writerows(rows)
        results[folder/f'N{ch}.csv']=stream.getvalue()
    folder.mkdir(parents=True,exist_ok=True)
    if any(f.exists() for f in results):raise ValueError('发现同名输出，请换一个新目录。')
    for f,content in results.items():
        with f.open('x',encoding='utf8',newline='') as stream:stream.write(content)
    return list(results)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=Path);p.add_argument('--student',action='store_true')
    p.add_argument('--chapter',type=int,choices=TOPICS)
    a=p.parse_args()
    try:
        for f in write(a.out,[a.chapter] if a.chapter else TOPICS,a.student):print(f)
    except (OSError,ValueError) as exc:sys.exit(str(exc))
