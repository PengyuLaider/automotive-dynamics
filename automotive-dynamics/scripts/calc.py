"""课程独立复算。SI 制，角度用 rad，转速 rpm 单独标明。位置参数见各子命令 --help。"""
import argparse,inspect,json,math,sys

def check(ok,why):
    if not ok:raise ValueError(why)
def positive(*xs):
    check(all(math.isfinite(x) and x>0 for x in xs),'质量、长度、刚度等正参数必须大于零。')
def frac(x):
    check(0<=x<=1,'比例应在 0 到 1 之间。')
def slip(v,w,r):
    """2A:17 前进车速 m/s、角速度 rad/s、有效半径 m。"""
    positive(r);check(min(v,w)>=0 and max(v,w)>0,'限前进行驶，静止零轮速时滑动率未定义。')
    u=w*r;s=(u-v)/max(v,u)
    if math.isclose(s,0,abs_tol=1e-12):s=0
    return dict(tread_m_s=u,Sx=s,percent=100*s,mode='滑转' if s>0 else '滑移' if s<0 else '纯滚动')
def circle(fz,mu,fx,fy=0,muy=None):
    """2B:2 单轮轮荷 N、纵向附着系数、需求纵向力 N。可指定 fy 和横向系数 muy。"""
    if muy is None:muy=mu
    positive(fz,mu,muy)
    a,b=fz*mu,fz*muy
    q=math.hypot(fx/a,fy/b)
    return dict(utilization=q,feasible=q<=1+1e-12,Fy_limit_N=b*math.sqrt(max(0,1-(fx/a)**2)) if abs(fx)<=a else None)
def drive(m,v,f,cda,rho,torque,ratio,eta,r,grade=0,delta=1,g=9.81):
    """3A:13–25 质量、地速 m/s、滚阻系数、CdA m²、空气密度、轴转矩 N·m、总速比、效率、半径。grade=tanθ。未验附着与转速上限。"""
    positive(m,rho,ratio,eta,r,g);frac(eta);check(min(v,cda,f,torque)>=0 and delta>=1,'检查车速、风阻面积、滚阻、驱动转矩及 δ。')
    t=math.atan(grade)
    roll=m*g*f*math.cos(t);hill=m*g*math.sin(t);wind=rho*cda*v*v/2
    ft=torque*ratio*eta/r;req=roll+hill+wind
    return dict(Ft_N=ft,Froll_N=roll,Fhill_N=hill,Fair_N=wind,need_N=req,ax_m_s2=(ft-req)/(m*delta),rpm=v*ratio*30/(math.pi*r),wheel_need_kW=req*v/1000,source_need_kW=req*v/(1000*eta) if req>=0 else None)
def gearing(nmax,r,ukmh,fgrade,tmax,eta):
    """3B:22–23 最高转速 rpm、半径、目标 km/h、爬坡所需轮力 N、峰值转矩、效率。只验两项必要条件。"""
    positive(nmax,r,ukmh,fgrade,tmax,eta);frac(eta)
    lo=fgrade*r/(tmax*eta);hi=.377*r*nmax/ukmh
    return dict(min_ratio=lo,max_ratio=hi,overlap=lo<=hi,check='有交集仍须按实际转速查转矩并验附着。')
def energy(draw,regen,aux,km):
    """3A:44–45、3B:3–4 电池端驱动支出、实际回充大小、附件支出均用正的 kWh，再给行程 km。"""
    positive(km);check(min(draw,regen,aux)>=0,'请以非负大小输入，回充只减一次。')
    net=draw+aux-regen
    return dict(net_kWh=net,Wh_km=1000*net/km,kWh_100km=100*net/km)
def brake(a,b,h,beta,mu,z,m=None,g=9.81):
    """4A:19–22 平路，质心至前轴 a、至后轴 b、质心高、前轴比例、路面附着、目标制动强度。忽略阻力，两轴等附着。未给 --m 时只报轴荷份额，提供质量 kg 后按 --g（默认 9.81）另算轴荷 N。"""
    positive(a,b,g);frac(beta);check(min(h,mu,z)>=0,'高度、附着和强度不得为负。')
    L=a+b
    if m is not None:positive(m)
    check(a>z*h,'目标工况后轮接地假设失效。')
    p=(b+z*h)/L
    f=z*beta/p;r=z*(1-beta)/(1-p)
    zf=mu*b/(beta*L-mu*h) if beta*L>mu*h else math.inf
    zr=mu*a/((1-beta)*L+mu*h) if (1-beta)*L+mu*h>0 else math.inf
    zlim=min(zf,zr);lift=h>0 and zlim>=a/h-1e-12
    first='后轴离地边界' if lift else '无附着' if not mu else '同步' if math.isclose(zf,zr) else '前轴' if zf<zr else '后轴'
    loads={} if m is None else dict(m_kg=m,g_m_s2=g,Fzf_N=m*g*p,Fzr_N=m*g*(1-p))
    return dict(**loads,front_load_fraction=p,rear_load_fraction=1-p,ideal_front_fraction=p,front_need=f,rear_need=r,mu_required=max(f,r),feasible=max(f,r)<=mu+1e-12,phi0=(L*beta-b)/h if h else None,limit=first,z_limit=zlim,efficiency=zlim/mu if mu else None)
def stop(v,d,delay=0,rise=0,reaction=0):
    """4A:24 初速 m/s、稳定减速度大小 m/s²。三段时间 s。含线性增压精确积分。"""
    positive(v,d);check(min(delay,rise,reaction)>=0,'时间不得为负。')
    if rise and v<=d*rise/2:
        t=math.sqrt(2*v*rise/d);s=v*delay+2*v*t/3;approx=None
    else:
        t=v/d+rise/2;approx=v*(delay+rise/2)+v*v/(2*d);s=approx-d*rise**2/24
    return dict(slide_approx_m=approx,braking_m=s,stopping_m=s+reaction*v,time_from_pedal_s=t+delay)
def blend(force,beta,motor,battery):
    """4B:3–5 总需求 N、前轴比例、电机与电池限值折算到轮边 N，前驱、附着和摩擦能力足够。"""
    frac(beta);check(min(force,motor,battery)>=0,'力以非负大小输入。')
    regen=min(force*beta,motor,battery)
    return dict(regen_N=regen,front_friction_N=force*beta-regen,rear_friction_N=force*(1-beta))
def steer(m,a,b,cf,cr,u,delta):
    """5A:7–13 质心至前后轴距离、整轴刚度幅值 N/rad、速度 m/s、前轮角 rad，质量 kg 在最前。"""
    positive(m,a,b,cf,cr,u);L=a+b;K=m*(b/cf-a/cr)/L**2
    if math.isclose(b/cf,a/cr,rel_tol=1e-13):K=0
    den=1+K*u*u
    result=dict(K_s2_m2=K,SM=cr/(cf+cr)-a/L,mode='不足转向' if K>0 else '过多转向' if K<0 else '中性转向',characteristic_m_s=1/math.sqrt(K) if K>0 else None,critical_m_s=1/math.sqrt(-K) if K<0 else None,stable_linear=den>1e-12)
    if den>1e-12:
        gain=u/L/den;r=gain*delta
        result.update(yaw_gain_s_inv=gain,r_rad_s=r,ay_m_s2=u*r,R_m=u/r if r else None,beta_rad=b*r/u-m*u*r*a/(L*cr))
    return result
def poles(real,imag):
    """5B:31 一对复共轭极点的实部和虚部，单位 s⁻¹。"""
    wn=math.hypot(real,imag);positive(wn);check(imag!=0,'本题需复共轭极点。')
    return dict(wn_rad_s=wn,fn_Hz=wn/(2*math.pi),fd_Hz=abs(imag)/(2*math.pi),zeta=-real/wn,stable=real<0)
def roll(track,h,ay,mu,g=9.81):
    """6B:6–9 轮距、质心高、横向加速度 m/s²、横向附着。水平刚体，无绊阻。"""
    positive(track,h,g);check(mu>=0,'附着不能为负。')
    s=track/(2*h);lt=abs(ay)/g/s
    return dict(SSF=s,LTR_demand=lt,first='同时' if math.isclose(mu,s) else '侧滑' if mu<s else '离地',two_sides_contact=lt<1,within_friction=abs(ay)/g<=mu+1e-12)
def bar(kf,kr,moment,bf,br):
    """6A:18 前后角刚度 N·m/rad、总弹性矩 N·m、前后轮距 m。仅弹性单侧转移。"""
    positive(kf,kr,bf,br);p=moment/(kf+kr)
    return dict(phi_rad=p,phi_deg=math.degrees(p),front_moment_Nm=p*kf,rear_moment_Nm=p*kr,front_shift_N=p*kf/bf,rear_shift_N=p*kr/br)
def ride(ms,mu,k,kt):
    """7A:4–6 车身 m2、车轮 m1、悬架 K、轮胎 Kt，kg 和 N/m。"""
    positive(ms,mu,k,kt)
    x=k/ms;y=(k+kt)/mu;P=x*kt/mu
    hi=(x+y+math.hypot(x-y,2*k/math.sqrt(ms*mu)))/2;lo=P/hi
    hz=lambda v:math.sqrt(v)/(2*math.pi)
    return dict(body_partial_Hz=hz(x),wheel_partial_Hz=hz(y),f1_Hz=hz(lo),f2_Hz=hz(hi),body_over_wheel=[k/(k-ms*v) for v in (lo,hi)])
def response(ms,mu,k,kt,c,freq,amp,g=9.81):
    """7A:12–20 双质量简谐输入，前四项同 ride，阻尼 N·s/m、频率 Hz、路面位移峰值 m。输出为峰值。"""
    positive(ms,mu,k,kt,g);check(min(c,freq,amp)>=0,'阻尼、频率和振幅不能为负。')
    s=2j*math.pi*freq;D=k+c*s
    det=(ms*s*s+D)*(mu*s*s+D+kt)-D*D
    check(abs(det)>1e-12*k*kt,'接近无阻尼共振，不能给有限稳态幅值。')
    z2=amp*D*kt/det;z1=amp*(ms*s*s+D)*kt/det
    return dict(body_m=abs(z2),wheel_m=abs(z1),acc_m_s2=abs(s*s*z2),stroke_m=abs(z2-z1),dynamic_ratio=abs(kt*(z1-amp))/((ms+mu)*g))
MODES=(slip,circle,drive,gearing,energy,brake,stop,blend,steer,poles,roll,bar,ride,response)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(required=True)
    for fn in MODES:
        a=sub.add_parser(fn.__name__,description=fn.__doc__,help=fn.__doc__);a.set_defaults(fn=fn)
        for k,x in inspect.signature(fn).parameters.items():
            if x.default is x.empty:a.add_argument(k,type=float)
            else:a.add_argument('--'+k,type=float,default=x.default,help='默认 '+str(x.default) if x.default is not None else '可选参数')
    args=vars(p.parse_args());fn=args.pop('fn')
    try:
        check(all(x is None or math.isfinite(x) for x in args.values()),'参数必须有限。')
        print(fn.__doc__);print(json.dumps(fn(**args),ensure_ascii=False,indent=2,allow_nan=False))
    except (ValueError,ArithmeticError) as e:sys.exit(str(e))
