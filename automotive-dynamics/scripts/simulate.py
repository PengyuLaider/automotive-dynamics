"""零初态前轮角阶跃和四分之一车过单凸包。参数、时程、摘要、曲线在同一目录。"""
import argparse,csv,json,math,sys
from pathlib import Path
from calc import steer,ride,check,positive
DEFAULTS={
 'yaw':dict(m=1500.,a=1.2,b=1.6,cf=80000.,cr=80000.,iz=2500.,u=20.,delta=0.02,dt=.002,time=5.),
 'bump':dict(ms=300.,mu=40.,k=18000.,kt=180000.,c=1500.,height=.025,width=2.,u=10.,dt=.001,time=3.)}
def step(fun,t,y,h):
    def shift(d,f):return [v+h*f*w for v,w in zip(y,d)]
    k1=fun(t,y);k2=fun(t+h/2,shift(k1,.5))
    k3=fun(t+h/2,shift(k2,.5));k4=fun(t+h,shift(k3,1))
    return [v+h*(a+2*b+2*c+d)/6 for v,a,b,c,d in zip(y,k1,k2,k3,k4)]
def step_metrics(rows,steady):
    """零初态。以解析稳态归一化，首达用插值，首个正向局部极大取采样点。"""
    result=dict(first_reach_s=None,first_peak_s=None,first_peak_rad_s=None,
                first_peak_pct=None,first_excess_pct=None)
    if not steady:return result
    for a,b in zip(rows,rows[1:]):
        u=a[2]/steady;v=b[2]/steady
        if u<1<=v:
            result['first_reach_s']=a[0]+(b[0]-a[0])*(1-u)/(v-u)
            break
    for j in range(1,len(rows)-1):
        a,b,d=rows[j-1][2]/steady,rows[j][2]/steady,rows[j+1][2]/steady
        if b>0 and b-a>1e-12 and b-d>1e-12:
            result.update(first_peak_s=rows[j][0],first_peak_rad_s=rows[j][2],
                          first_peak_pct=100*b,first_excess_pct=100*max(b-1,0))
            break
    return result

def simulate(mode,p):
    check(set(p)==set(DEFAULTS[mode]) and all(type(x) in (float,int) and math.isfinite(x) for x in p.values()),'请检查参数名及有限数值。')
    h=p['dt'];u=p['u'];end=p['time'];positive(h,end,u)
    n=round(end/h);check(2<=n<=500000 and math.isclose(n*h,end),'时长应为步长整数倍，步数 2 到 500000。')
    if mode=='yaw':
        m,a,b,cf,cr,iz,d=(p[k] for k in ('m','a','b','cf','cr','iz','delta'))
        positive(iz);theory=steer(m,a,b,cf,cr,u,d)
        check(theory['stable_linear'],'本实验比较稳定响应，请降低速度或更换工作点。')
        def ode(t,x):
            beta,r=x
            f=cf*(d-beta-a*r/u);g=cr*(-beta+b*r/u)
            return ((f+g)/(m*u)-r,(a*f-b*g)/iz)
        def row(t,x):
            return [t,x[0],x[1],u*(ode(t,x)[0]+x[1])]
        state=[0.,0.];headers=['t_s','beta_rad','yaw_rad_s','ay_m_s2']
    else:
        ms,mu,k,kt,c,H,w=(p[k] for k in ('ms','mu','k','kt','c','height','width'))
        theory=ride(ms,mu,k,kt);positive(w)
        check(c>=0 and end>=w/u and h<=min(w/u,1/theory['f2_Hz'])/15,'检查阻尼、时长，步长须分辨凸包和高阶振动。')
        def road(t):return H*(1-math.cos(2*math.pi*t*u/w))/2 if 0<=t<=w/u else 0
        def ode(t,x):
            z2,v2,z1,v1=x
            F=k*(z2-z1)+c*(v2-v1)
            return v2,-F/ms,v1,(F-kt*(z1-road(t)))/mu
        def row(t,x):
            return [t,road(t),ode(t,x)[1],x[0]-x[2],kt*(x[2]-road(t))/((ms+mu)*9.81),x[0],x[2]]
        state=[0.]*4;headers=['t_s','road_m','body_acc_m_s2','stroke_m','dynamic_ratio','body_m','wheel_m']
    rows=[]
    for i in range(n+1):
        t=i*h; vals=row(t,state)
        check(all(math.isfinite(v) and abs(v)<1e12 for v in vals),'积分发散，请检查参数与步长。')
        rows.append(vals)
        if i<n:state=step(ode,t,state,h)
    res=dict(samples=len(rows),theory=theory,abs_peak=max(abs(x[2]) for x in rows))
    if mode=='yaw':
        r=theory['r_rad_s']
        res.update(step_metrics(rows,r))
        res.update(final_yaw=rows[-1][2],abs_error=abs(rows[-1][2]-r),overshoot_pct=100*max(0,res['abs_peak']/abs(r)-1) if r else None)
    else:
        res.update(acc_rms=math.sqrt(sum(x[2]**2 for x in rows)/len(rows)),stroke_abs_max=max(abs(x[3]) for x in rows),dynamic_abs_max=max(abs(x[4]) for x in rows),linear_contact_ok=max(x[4] for x in rows)<1)
    return headers,rows,res
def plot(rows,label,ref):
    """按时程实际坐标绘制矢量折线图，保留栅格内极值。"""
    lo=min(0,min(x[2] for x in rows),ref or 0);hi=max(0,max(x[2] for x in rows),ref or 0)
    pad=(hi-lo)*.09 or 1;lo-=pad;hi+=pad
    X=lambda t:92+740*t/rows[-1][0]
    Y=lambda v:365-300*(v-lo)/(hi-lo)
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="440" viewBox="0 0 880 440">',
       '<rect width="880" height="440" fill="white"/>','<g font-family="Arial, Microsoft YaHei, sans-serif" fill="#142F48" font-size="15">',
       f'<text x="92" y="33" font-size="21" font-weight="bold">{label}</text>']
    for i in range(6):
        t=i/5*rows[-1][0];v=lo+(hi-lo)*i/5
        s+= [f'<path d="M92 {Y(v)} H832 M{X(t)} 65 V365" stroke="#D6E0E7"/>',
             f'<text x="80" y="{Y(v)+5}" text-anchor="end">{v:.3g}</text>',
             f'<text x="{X(t)}" y="391" text-anchor="middle">{t:.3g}</text>']
    s.append('<text x="462" y="424" text-anchor="middle">时间 t / s</text>')
    if ref is not None:
        s.append(f'<path d="M92 {Y(ref)} H832" stroke="#D46723" stroke-width="2" stroke-dasharray="7 5"/><text x="825" y="32" text-anchor="end" fill="#AA4411">稳态解析值 {ref:.5g} rad/s</text>')
    group=max(1,len(rows)//1450); points=[]
    for i in range(0,len(rows),group):
        part=rows[i:i+group]
        for x in sorted({tuple(fn(part,key=lambda a:a[2])) for fn in (min,max)}):
            points.append(f'{X(x[0]):.3f},{Y(x[2]):.3f}')
    s.append('<polyline fill="none" stroke="#006D79" stroke-width="2.5" points="'+' '.join(points)+'"/></g></svg>')
    return '\n'.join(s)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=DEFAULTS);ap.add_argument('--set',nargs='+',default=[],metavar='name=value')
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();p=DEFAULTS[a.mode].copy()
    for pair in a.set:
        k,v=pair.split('=',1);check(k in p,'未知参数 '+k);p[k]=float(v)
    header,rows,res=simulate(a.mode,p)
    yaw=a.mode=='yaw';ref=res['theory'].get('r_rad_s')
    label='转角阶跃下的横摆角速度  /  (rad/s)' if yaw else '单凸包激励下的车身加速度  /  (m/s²)'
    chart=plot(rows,label,ref)
    desc=(f"转角为 {p['delta']:g} rad，车速 {p['u']:g} m/s。按 5B 第15页两式用正轴刚度列式，5A 第12页解析稳态为 {ref:.6g} rad/s。末值为 {res['final_yaw']:.6g} rad/s，绝对误差 {res['abs_error']:.3g} rad/s。末点接近解析值只核验本次积分，仍需看时程是否收敛。" if yaw else
          f"凸包高度 {p['height']:g} m，宽度 {p['width']:g} m，车速 {p['u']:g} m/s。凸包内 q=H[1−cos(2πut/w)]/2，其余为零。按 7A 第4页联立运动方程。全记录车身加速度 RMS 为 {res['acc_rms']:.5g} m/s²，悬架动挠度绝对峰值 {1000*res['stroke_abs_max']:.5g} mm，相对动载绝对峰值 {res['dynamic_abs_max']:.4g}。"+('按本模型未出现轮胎卸载。' if res['linear_contact_ok'] else '模型预测有离地，离地后需改用单侧接触模型。'))
    a.out.mkdir(parents=True,exist_ok=True)
    check(not any((a.out/file).exists() for file in ['series.csv','run.json','curve.svg','实验小结.md']),'已有同名输出，请改用新目录。')
    with (a.out/'series.csv').open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
    (a.out/'curve.svg').write_text(chart,'utf8')
    (a.out/'run.json').write_text(json.dumps(dict(mode=a.mode,params=p,results=res),ensure_ascii=False,indent=2,allow_nan=False),'utf8')
    cmd='python scripts/simulate.py '+a.mode+' --set '+' '.join(f'{k}={v}' for k,v in p.items())+' --out rerun'
    if yaw:
        fmt=lambda key,unit: f"{res[key]:.5g} {unit}" if res[key] is not None else '未观测或无定义'
        desc+='\n\n按新版 5N 第 32、33 页，首次到达稳态为 '+fmt('first_reach_s','s')+'，首峰时间为 '+fmt('first_peak_s','s')+'。首峰与稳态之比为 '+fmt('first_peak_pct','%')+'，首峰相对超出量为 '+fmt('first_excess_pct','%')+'。首达按采样点间线性插值，首峰按采样点读取。'
    text=f'# {label.split("  /")[0]}\n\n{desc}\n\n![响应曲线](curve.svg)\n\n本次为线性模型数值实验，采用零初态和固定步长四阶 Runge–Kutta 法，步长 {p["dt"]} s，时长 {p["time"]} s。参数为教学输入，结果不代表实测。\n\n[采样数据](series.csv)　[参数与结果](run.json)\n\n从 Skill 根目录复算\n\n```text\n{cmd}\n```\n'
    (a.out/'实验小结.md').write_text(text,'utf8')
    print(desc)
if __name__=='__main__':
    try:main()
    except (ValueError,ArithmeticError,OSError) as e:sys.exit(str(e))
