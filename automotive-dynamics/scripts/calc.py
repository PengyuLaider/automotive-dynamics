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
    """5N:39、5B:31 一对复共轭极点的实部和虚部，单位 s⁻¹。"""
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
def inertia(m,r,wheel_j,engine_j,ratio,eta,force,load):
    """3A:24–25 质量 kg、半径 m、全部车轮和发动机惯量 kg·m²、总速比、效率、理论驱动力和行驶阻力 N。"""
    positive(m,r,ratio,eta)
    frac(eta)
    check(min(wheel_j,engine_j,force)>=0,'惯量与正向驱动力应为非负数。')
    dw=wheel_j/(m*r*r)
    de=engine_j*ratio**2*eta/(m*r*r)
    delta=1+dw+de
    return dict(delta_wheels=dw,delta_engine=de,delta=delta,equivalent_kg=delta*m,
                reserve_N=force-load,ax_m_s2=(force-load)/(delta*m))

def reserve(speed,ft,fw,weight,psi,eta,delta=1,g=9.81):
    """3A:23–27 车速 km/h、轮边驱动力 N、空气阻力 N、车重 N、道路阻力系数、效率。正向传动，未验附着。"""
    positive(weight,eta,g)
    frac(eta)
    check(min(speed,ft,fw)>=0 and delta>=1,'车速、力的大小非负，δ 不小于 1。')
    fd=weight*psi+fw
    df=ft-fd
    dp=df*speed/3600
    D=(ft-fw)/weight
    return dict(road_N=weight*psi,total_resistance_N=fd,force_margin_N=df,
                wheel_supply_kW=ft*speed/3600,wheel_need_kW=fd*speed/3600,
                wheel_margin_kW=dp,shaft_margin_kW=dp/eta if fd>=0 else None,
                D=D,psi=psi,D_margin=D-psi,ax_m_s2=df*g/(weight*delta))

def mfdd(vb,ve,sb,se):
    """4A:23 题定区段起、止车速 km/h，起、止行程读数 m。按距离平均，减速度取正。"""
    check(vb>ve>=0 and se>sb,'起始速度应高于结束速度，区段长度须为正。')
    return dict(distance_m=se-sb,mfdd_m_s2=(vb**2-ve**2)/(25.92*(se-sb)))

def evpoint(speed,ratio,r,eta,torque,base_rpm,max_rpm,required):
    """3B:16–23 车速 km/h、总速比、半径 m、效率、平台转矩 N·m、基速与最高转速 r/min、轮力需求 N。"""
    positive(ratio,r,eta,torque,base_rpm,max_rpm)
    frac(eta)
    check(speed>=0 and required>=0 and base_rpm<=max_rpm,'检查车速、需求和基速范围。')
    n=speed*ratio/(.377*r)
    ok=n<=max_rpm*(1+1e-12)
    t=torque*min(1,base_rpm/n if n else 1) if ok else None
    ft=t*ratio*eta/r if ok else None
    return dict(rpm=n,top_kmh=.377*r*max_rpm/ratio,
                region='转速超限' if not ok else '恒转矩' if n<=base_rpm else '恒功率',
                torque_Nm=t,force_N=ft,force_margin_N=ft-required if ok else None,
                meets_speed_force=ok and ft+1e-9>=required)

def evcase():
    """3B:19–23 复核实例一。按图中风阻系数及坡角取整值，功率 kW。计算口径与选型结论分开。"""
    G=1200*9.8
    f=.015
    cda=.30*1.89
    eta=.92
    u=120
    air=lambda v:cda*v**2/21.15
    total=G*f+air(u)
    # 1. 力乘速度。2. 各阻力项消耗的功率分别相加。
    p=total*u/(3600*eta)
    direct=(G*f*u/3600+cda*u**3/76140)/eta
    slope=G*(f*.98+.196)+air(15)+1.05*1200*.15
    exact=G*(f+.2)/math.hypot(1,.2)+air(15)+1.05*1200*.15
    climb=slope*15/(3600*eta)
    def endpoint(v,t):
        acc=v*(1-((t-.1)/t)**.5)/.36
        return (G*f+air(v)+1.05*1200*acc)*v/(3600*eta)
    # 低速平台与最高转速处转矩分别按图取 127.3 和 31.8，不假设图中的两条包络相同。
    bounds=gearing(6000,.287,120,round(slope,1),127.3,eta)
    return dict(printed_highway_kW=13.52,resistance_N=total,wheel_kW=total*u/3600,
                shaft_by_force_kW=p,shaft_by_power_kW=direct,
                slope_rounded_N=slope,slope_exact_N=exact,climb_kW=climb,
                rated_with_example_factor_kW=1.5*max(p,climb),
                end_50_in_8_kW=endpoint(50,8),end_100_in_20_kW=endpoint(100,20),
                speed_ratio_bounds=bounds,
                rpm_at_120_ratio_5_6=120*5.6/(.377*.287),
                force_at_6000_ratio_5_4_N=31.8*5.4*eta/.287,
                slope_point_ratio_5_6=evpoint(15,5.6,.287,eta,127.3,1500,6000,slope),
                note='按例题条件核查，末段拟合不能单独证明整段加速时间。')

def heading(speed,psi_deg,chi_deg):
    """1N:11 地速 m/s、车头方位与轨迹方向 °，共同基准，逆时针为正，平面。"""
    positive(speed)
    beta=(chi_deg-psi_deg+180)%360-180
    a=math.radians(beta);u=speed*math.cos(a);v=speed*math.sin(a)
    p=math.radians(psi_deg)
    return dict(beta_deg=beta,u_m_s=u,v_m_s=v,Xdot_m_s=u*math.cos(p)-v*math.sin(p),
                Ydot_m_s=u*math.sin(p)+v*math.cos(p))

def body(u,v,udot,vdot,yaw,m=None):
    """1N:11 水平车体系速度 m/s、分量导数 m/s²、横摆角速度 rad/s，可给质量 kg。"""
    ax=udot-yaw*v;ay=vdot+yaw*u
    d=dict(ax_m_s2=ax,ay_m_s2=ay)
    if m is not None:
        positive(m);d.update(Fx_N=m*ax,Fy_N=m*ay)
    return d

def drop(m,first,last,elapsed,cycles=1):
    """2N:40 线性欠阻尼。同向峰值幅度同单位，等效质量 kg、总用时 s、相隔完整周期数。"""
    positive(m,first,last,elapsed,cycles)
    check(int(cycles)==cycles and first>=last,'需同向峰值幅度不增，周期数为正整数。')
    sigma=math.log(first/last)/elapsed
    wd=math.tau*cycles/elapsed;wn=math.hypot(sigma,wd)
    return dict(decrement=sigma*elapsed/cycles,sigma_s_inv=sigma,wd_rad_s=wd,
                wn_rad_s=wn,zeta=sigma/wn,k_N_m=m*wn**2,c_Ns_m=2*m*sigma,
                check_last=first*math.exp(-sigma*elapsed))

def dugoff(sx,alpha,cx,ka,mu,fz):
    """2N:44 严格用页内 Sx、1+Sx，α 为 rad，纵滑刚度 N，带符号侧偏斜率 N/rad，μ、Fz N。"""
    positive(cx,mu,fz);check(-1<sx<=1 and abs(alpha)<math.pi/2 and ka!=0,'限 −1<Sx≤1，侧偏角绝对值小于 π/2，侧偏斜率非零。')
    x=cx*sx/(1+sx);y=ka*math.tan(alpha)/(1+sx)
    r=math.hypot(x,y);l=mu*fz/(2*r) if r else None
    fac=1 if l is None or l>=1 else l*(2-l)
    return dict(linear_Fx_N=x,linear_Fy_N=y,lam=l,factor=fac,Fx_N=x*fac,Fy_N=y*fac,
                utilization=r*fac/(mu*fz),branch='线性' if fac==1 else '折减')

def magic(x,b,c,d,e,sh=0,sv=0):
    """2N:44–45 X、B、C、D、E 及可选 Sh、Sv。按原拟合单位。输出值与该点导数。"""
    q=b*(x+sh);t=q-e*(q-math.atan(q));phi=c*math.atan(t)
    return dict(Y=d*math.sin(phi)+sv,dY_dX=b*c*d*math.cos(phi)*(1-e+e/(1+q*q))/(1+t*t),
                center_X=-sh,center_Y=sv,center_slope=b*c*d)

def converter(n,torque,i,k):
    """3N:8–12 泵轮转速 rpm、转矩 N·m、速比 nT/nP、变矩比 TT/TP，正向液力工况。"""
    positive(n,torque,k);frac(i);check(k*i<=1+1e-12,'被动变矩器效率超过 1，请检查速比或变矩比。')
    return dict(turbine_rpm=n*i,turbine_Nm=torque*k,eta=i*k,pump_kW=n*torque/9549,
                turbine_kW=n*torque*i*k/9549,loss_kW=n*torque*(1-i*k)/9549)

def economy(speed,rolling,cda,eta,aux=0):
    """3N:44–49 平路无风匀速，车速 km/h、滚阻 N、CdA m²、总效率、电池侧附件 kW。"""
    positive(speed,eta);frac(eta);check(min(rolling,cda,aux)>=0,'阻力、面积和附件耗电须非负。')
    a=rolling/(3.6*eta);b=cda/(21.15*3.6*eta);c=aux*1000
    optimum=(c/(2*b))**(1/3) if b and c else None
    total=a+b*speed**2+c/speed
    return dict(rolling_Wh_km=a,aero_Wh_km=b*speed**2,aux_Wh_km=c/speed,total_Wh_km=total,
                battery_kW=total*speed/1000,slope=2*b*speed-c/speed**2,
                interior_min_kmh=optimum,min_Wh_km=a+3*b*optimum**2 if optimum else None)

def cells(energy,volts,ah,boxes,vmin,vmax):
    """3N:66–76 教学额定量。需求 kWh、单体 V 和 Ah、等串数箱数、总电压下限与上限 V。"""
    positive(energy,volts,ah,boxes,vmin,vmax)
    check(int(boxes)==boxes and vmax>=vmin,'箱数须为整数，电压上下界须有序。')
    n=int(boxes);lo=n*math.ceil(vmin/(volts*n)-1e-12);hi=n*math.floor(vmax/(volts*n)+1e-12)
    check(lo>=1 and hi<=1000000 and (hi-lo)//n<10000,'请核对单位及枚举范围。')
    best=None;count=0
    for ns in range(lo,hi+1,n):
        parallel=max(1,math.ceil(1000*energy/(ns*volts*ah)-1e-12))
        count+=1
        candidate=(ns*parallel,ns,parallel)
        if best is None or candidate<best:best=candidate
    out=dict(feasible=bool(best),candidate_count=count,series_lower=lo,series_upper=hi)
    if best:
        num,ns,np=best
        out.update(series=ns,parallel=np,cells=num,series_per_box=ns//n,pack_V=ns*volts,
                   pack_Ah=np*ah,nominal_kWh=num*volts*ah/1000)
    return out

def wheel(v,w,r,m,inertia,tb,fz,sp,peak,slide):
    """4N:26–34 单轮瞬时量。m/s、rad/s、m、kg、kg·m²、制动力矩 N·m、轮荷 N、峰位、峰值及滑动系数。"""
    positive(v,r,m,inertia,fz,peak)
    check(0<=r*w<=v*(1+1e-12) and tb>=0 and 0<sp<1 and 0<=slide<=peak,'限向前制动，检查轮速与分段附着参数。')
    s=max(0.,1-r*w/v)
    mu=peak*s/sp if s<=sp else peak+(slide-peak)*(s-sp)/(1-sp)
    force=mu*fz;dv=-force/m;dw=(force*r-tb)/inertia
    raw=-r*dw/v+(1-s)*dv/v
    if w==0 and dw<0:dw=0.
    return dict(s=s,mu=mu,Fx_magnitude_N=force,dv_m_s2=dv,dw_rad_s2=dw,
                ds_s_inv=-r*dw/v+(1-s)*dv/v,free_ds_s_inv=raw,locked=w==0 and tb>=force*r)

def trailer(gz,ga,bz,ba):
    """4N:41–44 水平全挂简化，依次两车重量、各自制动力大小，均为 kN。压杆取正。"""
    positive(gz,ga);check(min(bz,ba)>=0,'制动力用大小。')
    z=(bz+ba)/(gz+ga);h=bz-gz*z
    if math.isclose(bz/gz,ba/ga,abs_tol=1e-12,rel_tol=1e-12):h=0.
    return dict(zZ=bz/gz,zA=ba/ga,z=z,compression_kN=h,other_side_kN=ga*z-ba,
                state='受压' if h>0 else '受拉' if h<0 else '零杆力',matched_BA_kN=ga*bz/gz)

def ackermann(length,track,radius):
    """5N:3 同轮距，轴距、轮距、后轴中心半径 m。低速纯滚。"""
    positive(length,track,radius);ri=radius-track/2;ro=ri+track
    check(ri>0,'转弯中心应位于内侧轮迹之外。')
    return dict(inner_deg=math.degrees(math.atan(length/ri)),outer_deg=math.degrees(math.atan(length/ro)),
                inner_rear_m=ri,inner_front_m=math.hypot(ri,length),
                offtrack_m=length**2/(math.hypot(ri,length)+ri),approx_m=length**2/(2*ri))

def gradient(u,length,slope,g=9.81):
    """5N:14–20 车速 m/s，轴距 m，恒速局部参考前轮转角斜率 rad/(ay/g)。"""
    positive(u,length,g)
    ref=g*length/u**2;excess=slope-ref
    if math.isclose(slope,ref,rel_tol=1e-10,abs_tol=1e-12):excess=0
    return dict(ackermann_slope=ref,angle_difference_slope=excess,local_K=excess/(g*length),
                mode='不足转向' if excess>0 else '过多转向' if excess<0 else '中性转向',
                branch='上升支' if slope>0 else '下降支' if slope<0 else '临界点')

def yawbalance(m,a,b,ay,moment,track):
    """5N:61–66 稳态，质量 kg、质心至前后轴距 m、侧加速度 m/s²、附加横摆力矩 N·m、轮距 m。左正。"""
    positive(m,a,b,track);force=m*ay
    return dict(front_N=(force*b-moment)/(a+b),rear_N=(force*a+moment)/(a+b),
                left_Fx_N=-moment/track,right_Fx_N=moment/track,delta_Fx_N=2*moment/track)

def yawfreq(m,a,b,cf,cr,iz,u,freq=0.6):
    """5N:23–39 正轴刚度二自由度横摆频响，kg、m、m、N/rad、N/rad、kg·m²、m/s；可指定 Hz。"""
    import cmath
    positive(m,a,b,cf,cr,iz,u);check(freq>=0,'频率需非负。')
    st=steer(m,a,b,cf,cr,u,0)
    check(st['stable_linear'],'临界或不稳定，不能报告稳态频响。')
    L=a+b
    h=(cf+cr)/(m*u)+(a*a*cf+b*b*cr)/(iz*u)
    d=cf*cr*L**2*(1+st['K_s2_m2']*u**2)/(m*iz*u*u)
    p=a*cf/iz;q=L*cf*cr/(m*iz*u)
    def at(f):
        s=1j*math.tau*f;H=(p*s+q)/(s*s+h*s+d)
        return dict(Hz=f,gain=abs(H),phase_deg=math.degrees(cmath.phase(H)))
    # x=ω²。对幅值平方 (p²x+q²)/(x²+(h²−2d)x+d²) 求导，正根用有理化形式。
    c=p*p*d*d-q*q*(h*h-2*d)
    x=c/(q*q+math.sqrt(q**4+p*p*c)) if c>0 else 0.
    peak=at(math.sqrt(x)/math.tau) if x else None
    s=cmath.sqrt(h*h-4*d)
    return dict(den=[1,h,d],num=[p,q],poles=[[w.real,w.imag] for w in ((-h+s)/2,(-h-s)/2)],
                fn_Hz=math.sqrt(d)/math.tau,zeta=h/(2*math.sqrt(d)),dc_gain=q/d,peak=peak,
                peak_ratio=peak['gain']/(q/d) if peak else None,at_01=at(.1),at_06=at(.6),requested=at(freq))

MODES=(slip,circle,drive,gearing,energy,brake,stop,blend,steer,poles,roll,bar,ride,response,inertia,reserve,mfdd,evpoint,evcase,heading,body,drop,dugoff,magic,converter,economy,cells,wheel,trailer,ackermann,gradient,yawbalance,yawfreq)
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
