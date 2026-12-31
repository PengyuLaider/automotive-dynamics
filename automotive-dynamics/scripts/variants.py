"""按新版五个典型物理页换参数。相同 seed 与同一章生成相同试题。"""
import argparse,math,random,sys
import calc
from work import export,FORMULAS

def variant(ch,seed):
    rng=random.Random(f'vd-1/{ch}/{seed}')
    choose=rng.choice
    def item(page,key,question,steps):
        return f'V{ch}',dict(q=question,card=key,source=page,
                            rubric=list(zip((3,4,3),steps)),equation=FORMULAS.get(key))
    if ch==1:
        sign=choose((-1,1));a,b=rng.randint(1,5),rng.randint(1,6)
        psi=sign*(180-a);chi=-sign*(180-b);v=rng.randint(12,28)
        q=calc.heading(v,psi,chi)
        return item('1N:11','K1-05',
            f'以东为零，逆时针为正。某车方位 {psi}°，地速方向 {chi}°，地速 {v} m/s。求主值侧偏角与车体系前向、左向速度，并用地面速度核对。',
            [f"将 χ−ψ 折回 [−180°,180°)，β={q['beta_deg']}°。",
             f"u=V cos β={q['u_m_s']:.3f} m/s，v=V sin β={q['v_m_s']:.3f} m/s。",
             f"转回地面为 ({q['Xdot_m_s']:.3f}, {q['Ydot_m_s']:.3f}) m/s，与 V(cos χ, sin χ) 一致。"])
    if ch==2:
        m=choose((32,36,40,45,48));n=choose((2,3,4));dt=round(n*choose((.08,.09,.11,.12)),2)
        last=choose((1,2,3));first=last*choose((2,3,4,5));d=calc.drop(m,first,last,dt,n)
        return item('2N:40','K2-19',
            f'线性欠阻尼下抛试验全程接地。等效质量 {m} kg，相隔 {n} 个完整周期的两同向峰距平衡点 {first}、{last} mm，历时 {dt:g} s。求衰减率、阻尼系数、刚度并回代。',
            [f"σ=ln({first}/{last})/{dt:g}={d['sigma_s_inv']:.4f} s⁻¹，ωd={d['wd_rad_s']:.4f} rad/s。",
             f"c=2mσ={d['c_Ns_m']:.2f} N·s/m，k=m(ωd²+σ²)={d['k_N_m']/1000:.3f} kN/m。",
             f"用包络 {first} exp(−σ×{dt:g})={last} mm，频率按 {n} 周计。"])
    if ch==3:
        f=choose((135,160,180));area=choose((.56,.64,.72));eta=choose((.85,.9,.92))
        aux=choose((.2,.8,1.2,2));l=choose((15,20,25));h=choose((45,55,65))
        a,b=[calc.economy(u,f,area,eta,aux) for u in (l,h)]
        lower=l if a['total_Wh_km']<b['total_Wh_km'] else h
        return item('3N:49','K3-31',
            f'平路无风，滚阻 {f} N，CdA={area} m²，总效率 {eta}，电池端附件 {aux} kW 恒定。比较 {l} 和 {h} km/h 匀速时的功率及等里程电耗，求连续模型的内部最优速度。',
            [f"令 U 用 km/h，e=({f}+{area}U²/21.15)/(3.6×{eta})+{1000*aux:g}/U，P=Ue/1000。",
             f"按题序为 {a['battery_kW']:.3f}、{b['battery_kW']:.3f} kW 和 {a['total_Wh_km']:.2f}、{b['total_Wh_km']:.2f} Wh/km。等里程选 {lower} km/h。",
             f"令 de/dU=0，正根 {a['interior_min_kmh']:.2f} km/h，二阶导数为正。实际车速还受可行区间限制。"])
    if ch==4:
        gz=choose((70,80,90,100));ga=choose((30,40,50));bz=gz*choose((.3,.4,.5))
        ba=ga*choose((.2,.3,.4,.5,.6));d=calc.trailer(gz,ga,bz,ba)
        return item('4N:43','K4-25',
            f'水平全挂列车忽略其余阻力。牵引车与挂车重量依次 {gz}、{ga} kN，自身制动力 {bz:g}、{ba:g} kN。求共同制动强度和辕杆力，压为正。只调挂车制动力，求无杆力条件。',
            [f"z=({bz:g}+{ba:g})/({gz}+{ga})={d['z']:.5f}。",
             f"H=BZ−GZ z=GA z−BA={d['compression_kN']:.3f} kN，{d['state']}。",
             f"两车自身制动强度相同，BA=GA BZ/GZ={d['matched_BA_kN']:g} kN。"])
    if ch==5:
        a=rng.randint(8,35)/10;b=rng.randint(13,47)/10;q=calc.poles(-a,b)
        return item('5N:39','K5-11',
            f'某线性横摆模型的复极点为 (−{a:g}±j{b:g}) s⁻¹。求无阻尼固有频率、阻尼振动频率和阻尼比。自由衰减同向相邻峰间隔是多少？',
            [f"ωn=√({a:g}²+{b:g}²)={q['wn_rad_s']:.4f} rad/s，fn={q['fn_Hz']:.4f} Hz。",
             f"fd={b:g}/(2π)={q['fd_Hz']:.4f} Hz，ζ={a:g}/ωn={q['zeta']:.4f}。",
             f"峰间隔为 1/fd={1/q['fd_Hz']:.4f} s，不能直接用 1/fn。"])
    raise ValueError('换参限第一至五章。')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed',required=True,type=int)
    p.add_argument('--chapter',type=int,choices=range(1,6))
    p.add_argument('--student',action='store_true',help='只给题面')
    p.add_argument('--out',help='指定新目录时导出 Markdown')
    p.add_argument('--docx',action='store_true')
    args=p.parse_args()
    if args.docx and not args.out:p.error('--docx 需配合 --out')
    items=[variant(ch,args.seed) for ch in ([args.chapter] if args.chapter else range(1,6))]
    title=f'汽车动力学换参练习　卷号 {args.seed}'
    if args.out:
        for f in export(items,args.out,title,args.student,args.docx):print(f.resolve())
        return
    print(title)
    for key,t in items:
        print(key,t['q'])
        if not args.student:
            for mark,line in t['rubric']:print(f'〔{mark} 分〕{line}')
            print('核对',t['source'],t['card'])

if __name__=='__main__':
    try:main()
    except (ValueError,ImportError,OSError) as e:sys.exit(str(e))
