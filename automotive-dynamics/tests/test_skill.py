"""从任意目录运行 python -B -X utf8 tests/test_skill.py。"""
import csv,importlib.util,io,json,math,re,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
S=ROOT/'scripts'
sys.path.insert(0,str(S))
from knowledge import DATA,SYMBOLS,render,grade
from work import export,get_items,FORMULAS
import calc as c
from simulate import simulate,DEFAULTS

def cli(*args,fail=False):
    with tempfile.TemporaryDirectory() as t:
        p=subprocess.run([sys.executable,'-B','-X','utf8',str(S/args[0]),*args[1:]],cwd=t,capture_output=True,encoding='utf8')
        if (p.returncode!=0)!=fail:raise AssertionError(p.stderr+p.stdout)
        return p.stderr if fail else p.stdout

class Library(unittest.TestCase):
    def test_sources(self):
        pages=DATA['pages']
        self.assertEqual(len(pages),sum(d['pages'] for d in DATA['docs'].values()))
        for k,v in DATA['docs'].items():
            for i in range(1,v['pages']+1):self.assertTrue(pages[f'{k}:{i}'])
        for group in ('cards','problems','quiz'):
            for v in DATA[group].values():
                for ref in [v['ref'],v.get('basis',v['ref'])]:
                    for tag in ref.split(','):
                        code,r=tag.split(':');nums=list(map(int,r.split('-')))
                        self.assertTrue(1<=nums[0]<=nums[-1]<=DATA['docs'][code]['pages'])
    def test_question_sources(self):
        qs=[v['ref'] for v in DATA['quiz'].values()]
        self.assertCountEqual(qs,[k for k,v in DATA['pages'].items() if '选·' in v or v.startswith('主观题·')])
    def test_card_and_symbol_links(self):
        for ch,_,_,_,key in SYMBOLS:self.assertEqual(DATA['cards'][key]['ch'],ch)
        for i in range(2,8):
            self.assertTrue(any(x['ch']==i for x in DATA['problems'].values()))
            self.assertTrue(any(x['ch']==i for x in DATA['quiz'].values()))
        for k,v in DATA['problems'].items():
            self.assertEqual(DATA['cards'][v['card']]['ref'],v['ref'])
            self.assertEqual(sum(p for p,_ in v['rubric']),10)
    def test_student_modes(self):
        for k,v in DATA['cards'].items():
            self.assertIn(v['q'],render(k,v,True))
            self.assertNotIn(v['answer'],render(k,v,True))
            self.assertNotIn(v['key'],render(k,v,True,True))
            self.assertIn(v['follow'],render(k,v,True,False,True))
        for k,v in DATA['quiz'].items():self.assertNotIn(v['note'],render(k,v,True))
        for k,v in DATA['problems'].items():
            for _,s in v['rubric']:self.assertNotIn(s,render(k,v,True))
    def test_partial_grade(self):
        r=DATA['problems']['Q4-02']
        self.assertIn('8/10',grade(r,[3,2,3]));self.assertIn('第 2 步',grade(r,[3,2,3]))
        for seq in [[4,2,3],[2,2],[3,3,math.nan]]:
            with self.assertRaises(ValueError):grade(r,seq)
    def test_queries_from_external_cwd(self):
        for q,key in [('K','K5-03'),('为什么车会甩尾','K4-08'),('利用附着系数','K4-05')]:
            self.assertIn(key,cli('knowledge.py','search',q,'--limit','2'))
        self.assertIn('5B:15',cli('knowledge.py','source-search','横摆角速度'))
        self.assertIn('K5-06',cli('knowledge.py','symbols','β'))
        self.assertIn('K4-03',cli('knowledge.py','symbols','β'))
        cli('knowledge.py','source-page','5B:41',fail=True)
    def test_student_only_draft_without_answer(self):
        with tempfile.TemporaryDirectory() as t:
            draft=Path(t)/'d.json'
            draft.write_text(json.dumps([dict(q='问题甲'),dict(q='问题乙',points=6)]),'utf8')
            cli('work.py','--draft',str(draft),'--out',t,'--student-only')
            text=(Path(t)/'作业题.md').read_text('utf8')
            self.assertIn('问题甲',text);self.assertIn('6 分',text);self.assertNotIn('满分',text)
            self.assertFalse((Path(t)/'参考解与评分.md').exists())
            with self.assertRaises(ValueError):get_items(file=draft)
    def test_student_assignment(self):
        with tempfile.TemporaryDirectory() as t:
            items=get_items(list(DATA['problems']))
            files=export(items,t,'六章',True)
            self.assertEqual(len(files),1);s=files[0].read_text('utf8')
            for _,v in items:
                self.assertIn(v['q'],s);self.assertNotIn(v['rubric'][-1][-1],s)
            with self.assertRaises(ValueError):export(items,t,'六章')
    def test_draft(self):
        with tempfile.TemporaryDirectory() as t:
            a=get_items(file=ROOT/'assets'/'自拟作业.json')
            files=export(a,t,'测试')
            self.assertNotIn('2880',files[0].read_text('utf8'));self.assertIn('2880',files[1].read_text('utf8'))
            with self.assertRaises(ValueError):get_items(['Q3-05','Q3-05'])
    @unittest.skipUnless(importlib.util.find_spec('docx'),'无可选依赖 python-docx')
    def test_docx_key_order_and_math(self):
        with tempfile.TemporaryDirectory() as t:
            files=export(get_items(['Q3-05','Q3-02','Q4-01','Q5-02']),t,'试验',docx=True)
            def xml(path):
                with zipfile.ZipFile(path) as z:
                    self.assertIsNone(z.testzip());return ET.fromstring(z.read('word/document.xml'))
            s=xml(files[1]);a=xml(files[3])
            self.assertFalse(s.findall('.//{*}oMath'))
            self.assertNotIn('6.4116',''.join(s.itertext()))
            current=0;bound=[]
            for p in a.findall('.//{*}p'):
                if ''.join(p.itertext()).startswith('第 '):current+=1
                if p.find('{*}oMath') is not None:bound.append((current,next(p.itertext()).strip()))
            self.assertEqual(bound,[(2,'Fw ='),(3,'Fz₁ ='),(4,'r =')])
    def test_submission_check(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'稿件.md';f.write_text('1.1 计算条件\n2.1 结果\n0.76\n参考文献\n[1] 假设题例','utf8')
            report=json.loads(cli('check_submission.py','paper',str(f)))
            self.assertEqual(report['显式数字分级标题数'],2)
            self.assertEqual(report['方括号文献条目估计'],1)
            self.assertIn('1200',cli('check_submission.py','video',str(f)))
    def test_refs(self):
        for f in ROOT.rglob('*.md'):
            for dest in re.findall(r'\]\(([^)]+)\)',f.read_text('utf8')):
                rel,_,fragment=dest.partition('#')
                target=(f.parent/rel).resolve() if rel else f
                self.assertTrue(target.is_relative_to(ROOT) and target.is_file(),(f,dest))
                if fragment:
                    self.assertIn('## '+fragment,target.read_text('utf8').splitlines(),(f,dest))

class Physics(unittest.TestCase):
    def test_slip(self):
        for w,expected in [(48,-.2),(75,.2),(60,0),(0,-1)]:self.assertAlmostEqual(c.slip(18,w,.3)['Sx'],expected)
        with self.assertRaises(ValueError):c.slip(0,0,.3)
    def test_circle(self):
        q=c.circle(4000,.8,1920,2700);self.assertFalse(q['feasible']);self.assertAlmostEqual(q['Fy_limit_N'],2560)
        self.assertEqual(c.circle(100,.5,60)['Fy_limit_N'],None)
        self.assertTrue(c.circle(4000,.8,0,2000,.5)['feasible'])
    def test_drive(self):
        self.assertAlmostEqual(c.drive(1500,20,.012,.6,1.2,0,8,.9,.3)['source_need_kW'],7.124)
        for rho,area,fw in [(1.225,.62,73.25),(1.206,.48,55.83)]:
            self.assertAlmostEqual(c.drive(1500,50/3.6,.01,area,rho,0,8,.9,.3)['Fair_N'],fw,places=2)
    def test_electric(self):
        q=c.gearing(6000,.287,120,2672.9,127.3,.92)
        self.assertFalse(q['overlap']);self.assertTrue(q['max_ratio']<5.6<q['min_ratio'])
        self.assertEqual(c.energy(16,3,1,80)['Wh_km'],175)
        with self.assertRaises(ValueError):c.energy(16,-3,1,80)
    def test_brake_limit(self):
        for be in [0,.3,.65,.8,1]:
            for mu in [.1,.3,.55,.9]:
                q=c.brake(1.2,1.6,.56,be,mu,.4,m=1500)
                critical=c.brake(1.2,1.6,.56,be,mu,q['z_limit'])
                self.assertAlmostEqual(critical['mu_required'],mu)
                self.assertAlmostEqual(q['Fzf_N']+q['Fzr_N'],1500*9.81)
                self.assertLessEqual(q['z_limit'],mu+1e-10)
        q=c.brake(1.2,1.6,.56,.65,.5,.5)
        self.assertEqual(q['limit'],'后轴');self.assertAlmostEqual(q['z_limit'],10/21)
        self.assertFalse(q['feasible']);self.assertAlmostEqual(q['rear_need'],.53260869565)
    def test_unspecified_mass(self):
        q=c.brake(1.2,1.6,.56,.65,.5,.5)
        self.assertNotIn('Fzf_N',q);self.assertAlmostEqual(q['front_load_fraction'],1.88/2.8)
        z=c.brake(1.2,1.6,.56,.65,.5,.5,m=1500,g=10)
        self.assertAlmostEqual(z['Fzf_N']+z['Fzr_N'],15000)
    def test_synchronous(self):
        self.assertEqual(c.brake(1,1,.5,.625,.5,.5)['limit'],'同步')
        self.assertIsNone(c.brake(1,1,0,.5,.5,.5)['phi0'])
        with self.assertRaises(ValueError):c.brake(1,1,1,.6,.5,1)
    def test_stop(self):
        q=c.stop(20,8,.1,.4,.8);self.assertEqual(q['slide_approx_m'],31)
        self.assertAlmostEqual(q['stopping_m'],47-8*.4**2/24)
        self.assertEqual(c.stop(20,8)['braking_m'],25)
        self.assertIsNone(c.stop(.1,8,rise=.4)['slide_approx_m'])
    def test_blend(self):
        for bat in (0,2200,5000):
            b=c.blend(5000,.7,2800,bat);self.assertEqual(sum(b.values()),5000);self.assertLessEqual(b['regen_N'],bat)
    def test_steering(self):
        for cr,R in [(135300,240.01),(115000,200),(100000,160)]:
            s=c.steer(2300,1.5,1.5,115000,cr,20,.015)
            self.assertAlmostEqual(s['R_m'],R,places=3);self.assertAlmostEqual(s['r_rad_s'],20/s['R_m'])
        self.assertNotIn('R_m',c.steer(2300,1.5,1.5,115000,100000,45,.015))
    def test_poles(self):
        q=c.poles(-1.486,1.668)
        self.assertAlmostEqual(q['fn_Hz'],.35554017);self.assertAlmostEqual(q['zeta'],.66519697)
        self.assertNotEqual(q['fn_Hz'],q['fd_Hz'])
    def test_roll(self):
        s=c.roll(1.6,.8,4.905,.7);self.assertEqual(s['first'],'侧滑');self.assertEqual(s['LTR_demand'],.5)
        a=c.bar(40000,40000,4000,1.6,1.6);b=c.bar(60000,40000,4000,1.6,1.6)
        self.assertLess(b['phi_rad'],a['phi_rad']);self.assertGreater(b['front_shift_N'],a['front_shift_N'])
    def test_ride(self):
        q=c.ride(300,40,18000,180000)
        self.assertAlmostEqual(q['f1_Hz'],1.17478287);self.assertAlmostEqual(q['f2_Hz'],11.20377917)
        self.assertLess(math.prod(q['body_over_wheel']),0)
        w=c.response(300,40,18000,180000,1500,0,.01)
        self.assertAlmostEqual(w['wheel_m'],.01);self.assertAlmostEqual(w['stroke_m'],0)
    def test_time_convergence(self):
        for kind,p in DEFAULTS.items():
            _,a,stats=simulate(kind,p)
            _,b,_=simulate(kind,dict(p,dt=p['dt']/2))
            err=max(abs(x[2]-y[2]) for x,y in zip(a,b[::2]))
            self.assertLess(err,1e-8 if kind=='yaw' else 1e-5)
            if kind=='yaw':self.assertLess(stats['abs_error'],1e-7)
            else:self.assertTrue(stats['linear_contact_ok'])
    def test_simulation_files(self):
        with tempfile.TemporaryDirectory() as t:
            cli('simulate.py','yaw','--out',t)
            path=Path(t);ET.parse(path/'curve.svg')
            with (path/'series.csv').open(encoding='utf-8-sig') as stream:
                self.assertEqual(len(list(csv.reader(stream))),2502)
            cli('simulate.py','yaw','--out',t,fail=True)
class CourseFigures(unittest.TestCase):
    def test_figure_pairs(self):
        import figures
        for spec in figures.curves():
            key=spec[0]
            chapter=(ROOT/'references/chapters'/(key[1]+'.md')).read_text('utf8')
            for student,folder in [(True,'exam'),(False,'figures')]:
                path=ROOT/'assets'/folder/(key+'.svg')
                self.assertIn(folder+'/'+path.name,chapter)
                raw=path.read_text('utf8')
                self.assertEqual(raw,figures.render(spec,student))
                tree=ET.fromstring(raw)
                self.assertFalse(tree.findall('.//{*}script'))
                self.assertEqual(len(tree.findall('.//{*}polyline')),0 if student else len(spec[6]))
                if student:
                    self.assertNotIn(spec[-2],raw)
                    self.assertNotIn('计算图解',raw)
                    self.assertNotIn('<circle',raw)
        self.assertEqual(len(list((ROOT/'assets/exam').glob('*.svg'))),18)

    def test_export_student_only(self):
        with tempfile.TemporaryDirectory() as t:
            cli('figures.py','--out',t,'--id','F4-02','--student')
            files=[p.relative_to(t).as_posix() for p in Path(t).rglob('*') if p.is_file()]
            self.assertEqual(files,['exam/F4-02.svg'])
            cli('figures.py','--out',t,fail=True)

    def test_problem_book(self):
        student=(ROOT/'references/practice.md').read_text('utf8')
        key=(ROOT/'references/answers.md').read_text('utf8')
        for q,item in DATA['problems'].items():
            self.assertIn(q,student)
            self.assertIn(item['q'],student)
            self.assertIn(item['q'],key)
            for mark,step in item['rubric']:
                self.assertIn(step,key)
                self.assertNotIn(step,student)

class LongitudinalReview(unittest.TestCase):
    def test_note_index(self):
        refs=DATA['notes']
        self.assertEqual(len(refs),35)
        self.assertEqual(sum(bool(t['ref']) for t in refs.values()),33)
        for note in refs.values():
            for page in note['ref'].split(',') if note['ref'] else []:self.assertIn(page,DATA['pages'])
            for cid in note['cards']:self.assertIn(cid,DATA['cards'])
            for qid in note['problems']:self.assertIn(qid,DATA['problems'])
        self.assertIn('K3-22',cli('knowledge.py','notes','B05'))
        self.assertIn('4A:23',cli('knowledge.py','notes','B18'))
        self.assertIn('K3-19',cli('knowledge.py','search','一档加速能力一定比二档强吗','--limit','1'))
        cli('knowledge.py','notes','A99',fail=True)

    def test_notes_without_answers(self):
        s=cli('knowledge.py','notes','A02','--student','--limit','10')
        self.assertEqual(len(s.strip().splitlines()),10)
        for key in DATA['notes']['A02']['cards']:
            self.assertIn(DATA['cards'][key]['q'],s)
            self.assertNotIn(DATA['cards'][key]['answer'],s)
        follow=cli('knowledge.py','notes','B18','--follow-only','--student')
        self.assertIn(DATA['cards']['K4-16']['follow'],follow)
        self.assertNotIn(DATA['cards']['K4-16']['key'],follow)

    def test_mfdd_and_braking(self):
        self.assertAlmostEqual(c.mfdd(72,18,13,38)['mfdd_m_s2'],7.5)
        self.assertAlmostEqual(c.mfdd(72,18,0,25)['mfdd_m_s2'],7.5)
        for args in ((72,18,8,8),(70,80,0,40),(80,-5,2,18)):
            with self.assertRaises(ValueError):c.mfdd(*args)
        self.assertEqual(c.brake(1.2,1.6,.56,4.7/7,.5,.5)['limit'],'同步')

    def test_inertia_counterexample(self):
        a,b=[c.inertia(1200,.30,4,.25,i,.90,f,300) for i,f in [(12,3300),(6,2900)]]
        self.assertGreater(a['reserve_N'],b['reserve_N'])
        self.assertLess(a['ax_m_s2'],b['ax_m_s2'])
        self.assertAlmostEqual(a['delta_engine'],4*b['delta_engine'])
        self.assertAlmostEqual(b['ax_m_s2'],1.94837635,7)

    def test_ev_recalculation(self):
        v=c.evcase()
        self.assertAlmostEqual(v['shaft_by_power_kW'],v['shaft_by_force_kW'])
        self.assertAlmostEqual(v['shaft_by_force_kW'],20.37835338,7)
        self.assertGreater(v['wheel_kW'],v['printed_highway_kW'])
        self.assertAlmostEqual(v['end_100_in_20_kW'],39.87263283,7)
        self.assertAlmostEqual(v['slope_rounded_N'],2672.863915,5)
        self.assertFalse(v['speed_ratio_bounds']['overlap'])
        self.assertFalse(v['slope_point_ratio_5_6']['meets_speed_force'])
        self.assertIsNone(c.evpoint(120,5.6,.287,.92,127.3,1500,6000,562.44)['force_N'])
        self.assertAlmostEqual(c.evpoint(30,7,.30,.9,160,1500,6000,3000)['force_N'],2714.4)
        self.assertEqual(c.evpoint(0,7,.30,.9,160,1500,6000,3000)['torque_Nm'],160)
        with self.assertRaises(ValueError):c.evpoint(10,7,.30,.9,160,6500,6000,20)

    def test_three_views(self):
        from balance import EXAMPLES,sample,diagram
        for mode,cfg in EXAMPLES.items():
            curves,road=sample(cfg)
            self.assertEqual(len(curves),len(cfg['ratios']))
            svg=ET.fromstring(diagram(cfg))
            labels=[t.text for t in svg.findall('.//{*}text')]
            self.assertNotIn('0 挡',labels)
            self.assertIn(str(len(curves))+' 挡',labels)
            self.assertAlmostEqual(road[0]['psi'],.012)
            for row in (r for section in curves for r in section):
                df=row['force_margin_N']
                self.assertAlmostEqual(df/14715,row['D_margin'])
                self.assertAlmostEqual(df*row['speed_kmh']/3600,row['wheel_margin_kW'])
                self.assertAlmostEqual(row['wheel_supply_kW']-row['wheel_need_kW'],row['wheel_margin_kW'])
            if mode=='ice':
                zeros=[r for r in curves[-1] if abs(r['force_margin_N'])<1e-5]
                self.assertEqual(len(zeros),1)
                self.assertAlmostEqual(zeros[0]['speed_kmh'],184.6904,4)
            else:
                self.assertGreater(curves[0][-1]['force_margin_N'],800)
                self.assertAlmostEqual(curves[0][-1]['speed_kmh'],127.2375)
        with self.assertRaises(ValueError):sample(dict(EXAMPLES['ice'],ratios=[1,2]))
        with self.assertRaises(ValueError):sample(dict(EXAMPLES['ev'],efficiency=0))

    def test_three_view_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)
            cli('balance.py','--example','ice','--out',str(t/'full'))
            src=t/'full'/'vehicle.json'
            cli('balance.py','--config',str(src),'--out',str(t/'plain'),'--student')
            self.assertEqual(sorted(p.name for p in (t/'plain').iterdir()),['blank.svg','vehicle.json'])
            self.assertFalse(ET.parse(t/'plain'/'blank.svg').findall('.//{*}polyline'))
            self.assertNotIn('184.69',(t/'plain'/'blank.svg').read_text('utf8'))
            cli('balance.py','--out',str(t/'plain'),fail=True)

    @unittest.skipUnless(importlib.util.find_spec('docx'),'未装可选依赖 python-docx')
    def test_ten_new_questions(self):
        ids=['Q2-06']+['Q3-%02d'%q for q in range(6,11)]+['Q4-%02d'%q for q in range(6,10)]
        with tempfile.TemporaryDirectory() as tmp:
            items=get_items(ids)
            outputs=export(items,tmp,'专题',docx=True)
            self.assertIn('满分 100 分',outputs[0].read_text('utf8'))
            for f in [outputs[1],outputs[3]]:
                with zipfile.ZipFile(f) as z:
                    root=ET.fromstring(z.read('word/document.xml'))
                    teacher=f==outputs[3]
                    self.assertEqual(len(root.findall('.//{*}oMath')),9 if teacher else 0)
                    text=''.join(root.itertext())
                    for key,v in items:
                        for mark,step in v['rubric']:
                            self.assertEqual(step in text,teacher)


class Latest(unittest.TestCase):
    def test_all_five_books(self):
        from knowledge import page_key
        self.assertEqual([DATA['docs'][f'{i}N']['pages'] for i in range(1,6)],[19,45,86,47,67])
        self.assertEqual(len(DATA['pages']),653)
        self.assertEqual(set(DATA['lessons']),{k for k in DATA['pages'] if 'N:' in k})
        for i in (2,3):
            a,b=(DATA['docs'][f'{i}{s}'] for s in 'NA')
            self.assertEqual(a['name'],b['name'])
            for field in ('sha256','folder'):self.assertNotEqual(a[field],b[field])
        for page,d in DATA['lessons'].items():
            self.assertEqual(page_key(page),page)
            self.assertTrue(d['prompt'])
            self.assertTrue(d['cards'] or page.endswith(':1') or page in ('1N:15','1N:16'))
            for k in d['cards']:self.assertTrue(DATA['cards'][k]['latest'])
            for k in d['exercises']:self.assertIn(DATA['problems'][k]['card'],d['cards'])
            for k in d['quiz']:self.assertEqual(DATA['quiz'][k]['ref'],page)
        self.assertEqual(DATA['quiz']['S2N-22']['related'],'S2A-24')
        self.assertEqual(DATA['quiz']['S2N-23']['related'],'S2A-25')
        self.assertEqual(DATA['quiz']['S3N-49']['points'],10)
        self.assertEqual(DATA['crosswalk']['5B:31'],['5N:39'])
    def test_crosswalk_in_both_directions(self):
        def expand(spec):
            for part in filter(None,spec.split(',')):
                book,nums=part.split(':');lo,*hi=nums.split('-')
                for n in range(int(lo),int((hi or [lo])[0])+1):yield f'{book}:{n}'
        forward={(key,n) for n,item in DATA['lessons'].items() for key in expand(item['old'])}
        self.assertEqual(forward,{(old,n) for old,new in DATA['crosswalk'].items() for n in new})
        for k,t in DATA['cards'].items():
            self.assertEqual(set(expand(t.get('latest',''))),{n for n,v in DATA['lessons'].items() if k in v['cards']})
    def test_new_page_and_recall(self):
        from knowledge import page_key
        for query in ['3N:49','3:049','第三章第49页','第三章 第四十九页','3n：49']:
            self.assertEqual(page_key(query),'3N:49')
        self.assertEqual(page_key('3',5),'5N:3')
        for term in ['1N:20','5N:68','6:4','3A:49','1:0','3N:49.5','3N:1-9']:
            with self.assertRaises(ValueError):page_key(term)
        s=cli('knowledge.py','lesson','第三章第49页','--student')
        self.assertIn('电耗',s)
        for token in ('评分','讲评','1000P0','K3-31','Q3-14','10 分'):self.assertNotIn(token,s)
        self.assertIn('Q3-14',cli('knowledge.py','lesson','3N:49'))
        self.assertIn('5N:39',cli('knowledge.py','lesson','5B:31'))
        self.assertIn('3N:62',cli('knowledge.py','notes','B05'))
        self.assertIn('标色',cli('knowledge.py','source-page','2N:22','--student','--out','t.png',fail=True))
        self.assertIn('不一致',cli('knowledge.py','lesson','3A:3','--edition','latest',fail=True))
        self.assertIn('K3-31',cli('knowledge.py','search','电动车是不是越慢越省电','--limit','1'))
        self.assertIn('K1-05',cli('knowledge.py','symbols','χ'))
        self.assertEqual(len(cli('knowledge.py','quiz','--edition','latest','--student').strip().split('\n\n')),3)
    def test_rotation_is_orthogonal(self):
        d=c.heading(20,178,-176)
        self.assertEqual(d['beta_deg'],6)
        self.assertAlmostEqual(math.hypot(d['u_m_s'],d['v_m_s']),20)
        self.assertAlmostEqual(d['Xdot_m_s'],20*math.cos(math.radians(-176)))
        self.assertAlmostEqual(d['Ydot_m_s'],20*math.sin(math.radians(-176)))
        q=c.body(16,1,-2,.3,.25,1200)
        self.assertAlmostEqual(q['Fx_N'],-2700);self.assertAlmostEqual(q['Fy_N'],5160)
        self.assertEqual(c.body(10,0,0,0,.2)['ay_m_s2'],2)
        with self.assertRaises(ValueError):c.heading(0,30,0)
    def test_drop_identification(self):
        m,wn,z=35,75,.18
        dt=4*math.pi/(wn*math.sqrt(1-z*z))
        d=c.drop(m,10,10*math.exp(-wn*z*dt),dt,2)
        self.assertAlmostEqual(d['k_N_m'],m*wn**2);self.assertAlmostEqual(d['c_Ns_m'],2*m*wn*z)
        self.assertAlmostEqual(d['zeta'],z)
        for vals in [(40,2,8,.2,2),(40,8,2,.2,1.5),(40,8,2,0,1)]:
            with self.assertRaises(ValueError):c.drop(*vals)
    def test_combined_force_and_magic(self):
        for slip in (-.9,-.2,-.01,0,.03,.8):
            q=c.dugoff(slip,.04,80000,-60000,.75,4000)
            self.assertLessEqual(math.hypot(q['Fx_N'],q['Fy_N']),3000.000001)
            self.assertLess(q['Fy_N'],0)
            self.assertAlmostEqual(q['Fx_N']*q['linear_Fy_N'],q['Fy_N']*q['linear_Fx_N'],5)
        self.assertIsNone(c.dugoff(0,0,80000,-60000,.75,4000)['lam'])
        with self.assertRaises(ValueError):c.dugoff(-1,0,80000,-60000,.75,4000)
        mf=lambda x:c.magic(x,10,1.3,4000,.9,.01,-50)
        self.assertEqual(mf(-.01)['Y'],-50)
        self.assertEqual(mf(-.01)['dY_dX'],52000)
        h=1e-6;x=.04
        self.assertAlmostEqual(mf(x)['dY_dX'],(mf(x+h)['Y']-mf(x-h)['Y'])/(2*h),3)
    def test_converter_matching(self):
        q=c.converter(2000,180,.55,1.5)
        self.assertAlmostEqual(q['eta'],.825);self.assertAlmostEqual(q['turbine_Nm'],270)
        self.assertAlmostEqual(q['pump_kW'],q['loss_kW']+q['turbine_kW'])
        self.assertEqual(c.converter(2000,180,0,2)['turbine_kW'],0)
        with self.assertRaises(ValueError):c.converter(2000,180,.9,1.5)
    def test_energy_per_distance(self):
        def ev(s,aux=1.5):return c.economy(s,150,.60,.9,aux)
        d=ev(15);e=ev(45)
        self.assertLess(d['battery_kW'],e['battery_kW'])
        self.assertAlmostEqual(d['total_Wh_km'],148.26635,5);self.assertAlmostEqual(e['total_Wh_km'],97.36013,5)
        self.assertLess(ev(15,0)['total_Wh_km'],ev(45,0)['total_Wh_km'])
        self.assertIsNone(ev(15,0)['interior_min_kmh'])
        v=d['interior_min_kmh']
        self.assertAlmostEqual(v,44.08137,5);self.assertAlmostEqual(ev(v)['slope'],0)
        for u in (v-1,v+1):self.assertGreater(ev(u)['total_Wh_km'],ev(v)['total_Wh_km'])
        with self.assertRaises(ValueError):ev(0)
    def test_integer_voltage_constraints(self):
        q=c.cells(162,3.2,80,10,520,550)
        self.assertEqual([q['series'],q['parallel'],q['pack_V']],[170,4,544])
        self.assertAlmostEqual(c.cells(162,3.2,80,10,512,512)['nominal_kWh'],163.84)
        self.assertFalse(c.cells(162,3.2,80,10,520,540)['feasible'])
        with self.assertRaises(ValueError):c.cells(162,3.2,80,10.1,520,550)
    def test_braked_wheel(self):
        def wheel(w,T):return c.wheel(20,w,.30,400,1.2,T,4000,.2,.8,.6)
        d=wheel(60,540);self.assertAlmostEqual(d['s'],.1);self.assertAlmostEqual(d['ds_s_inv'],.57)
        h=1e-6
        slope=(1-.3*(60+h*d['dw_rad_s2'])/(20+h*d['dv_m_s2'])-d['s'])/h
        self.assertAlmostEqual(slope,d['ds_s_inv'],5)
        self.assertTrue(wheel(0,1000)['locked']);self.assertEqual(wheel(0,1000)['ds_s_inv'],0)
        self.assertLess(wheel(0,0)['ds_s_inv'],0)
    def test_trailer_equilibrium(self):
        for ba,H in [(12,16/3),(20,0),(28,-16/3)]:
            d=c.trailer(80,40,40,ba)
            self.assertAlmostEqual(d['compression_kN'],H);self.assertAlmostEqual(d['other_side_kN'],H)
            self.assertAlmostEqual(40-H,80*d['z']);self.assertAlmostEqual(ba+H,40*d['z'])
    def test_steer_geometry_and_local_gradient(self):
        q=c.ackermann(2.8,1.6,6)
        cot=lambda deg:1/math.tan(math.radians(deg))
        self.assertAlmostEqual(cot(q['outer_deg'])-cot(q['inner_deg']),1.6/2.8)
        self.assertGreater(q['approx_m'],q['offtrack_m'])
        for slope,mode in ((.04,'过多转向'),(.0686,'中性转向'),(.09,'不足转向')):
            self.assertEqual(c.gradient(20,2.8,slope,9.8)['mode'],mode)
        self.assertEqual(c.gradient(20,2.8,0)['branch'],'临界点')
    def test_direct_moment(self):
        d=c.yawbalance(1500,1.2,1.6,4,840,1.6)
        self.assertAlmostEqual(d['front_N']+d['rear_N'],6000)
        self.assertAlmostEqual(1.2*d['front_N']-1.6*d['rear_N']+840,0)
        self.assertAlmostEqual(.8*(d['right_Fx_N']-d['left_Fx_N']),840)
    def test_transfer_from_two_force_equations(self):
        import cmath
        m,a,b,cf,cr,iz,u=1500,1.2,1.6,80000,80000,2500,20
        response=lambda f:c.yawfreq(m,a,b,cf,cr,iz,u,f)
        for freq in [0,.1,.6,1.2,3]:
            s=2j*math.pi*freq
            aa=m*u*s+cf+cr;ab=m*u+(a*cf-b*cr)/u
            ba=a*cf-b*cr;bb=iz*s+(a*a*cf+b*b*cr)/u
            r=(aa*a*cf-ba*cf)/(aa*bb-ab*ba)
            d=response(freq)['requested']
            self.assertAlmostEqual(abs(r),d['gain'])
            self.assertAlmostEqual(math.degrees(cmath.phase(r)),d['phase_deg'])
        peak=response(0)['peak']
        for step in (-.01,.01):self.assertGreater(peak['gain'],response(peak['Hz']+step)['requested']['gain'])
        n=c.yawfreq(1500,1.4,1.4,70000,70000,2500,20)
        self.assertIsNone(n['peak']);self.assertAlmostEqual(n['dc_gain'],20/2.8)
        self.assertAlmostEqual(n['at_06']['gain'],98000/abs(2500*1.2j*math.pi+2*1.4**2*70000/20))
        with self.assertRaises(ValueError):c.yawfreq(1500,1.6,1.2,90000,30000,2500,45)
    def test_latest_assignments(self):
        previous={1:0,2:6,3:10,4:9,5:5,6:5,7:5}
        items=get_items([k for k,v in DATA['problems'].items() if int(k.split('-')[1])>previous[v['ch']]])
        self.assertTrue(all('N:' in v['ref'] for _,v in items))
        self.assertEqual(len(items),22)
        word=bool(importlib.util.find_spec('docx'))
        with tempfile.TemporaryDirectory() as tmp:
            outputs=export(items,tmp,'五章核验',docx=word)
            for f in outputs:
                teacher=f.stem=='参考解与评分'
                if f.suffix=='.docx':
                    with zipfile.ZipFile(f) as z:
                        root=ET.fromstring(z.read('word/document.xml'))
                        n=sum(v['card'] in FORMULAS for _,v in items) if teacher else 0
                        self.assertEqual(len(root.findall('.//{*}oMath')),n)
                        text=''.join(root.itertext())
                else:text=f.read_text('utf8')
                self.assertIn('满分 220 分',text)
                for key,v in items:
                    if not teacher:self.assertIn(v['q'],text)
                    for _,step in v['rubric']:self.assertEqual(step in text,teacher)


class LessonPractice(unittest.TestCase):
    def test_metrics_sign_and_time(self):
        from simulate import step_metrics
        for sign in (-1,1):
            rows=[(t,0,r*sign) for t,r in ((0,0),(.3,.19),(.4,.21),(.55,.24),(.6,.23))]
            q=step_metrics(rows,.2*sign)
            self.assertAlmostEqual(q['first_reach_s'],.35)
            self.assertEqual(q['first_peak_s'],.55)
            self.assertAlmostEqual(q['first_peak_pct'],120)
            self.assertAlmostEqual(q['first_excess_pct'],20)
            for steady in (0,.8*sign):
                d=step_metrics(rows[:3],steady)
                self.assertIsNone(d['first_peak_s']);self.assertIsNone(d['first_reach_s'])
        for angle in (.02,-.02):
            _,_,d=simulate('yaw',dict(DEFAULTS['yaw'],delta=angle))
            self.assertAlmostEqual(d['first_peak_pct'],103.2,3)
            self.assertAlmostEqual(d['first_reach_s'],.33242,5)
    def test_student_lookup_boundaries(self):
        for args in [('source-search','制动强度'),('source-page','4N:43'),('review','K4-25')]:
            s=cli('knowledge.py',*args,'--student')
            self.assertNotIn('零关联力',s);self.assertNotIn('也能零杆力',s)
        self.assertIn('1.668',cli('knowledge.py','lesson','5N:39','--student'))
        self.assertIn('2ζω₀s',cli('knowledge.py','lesson','5N:25'))
    def test_variant_bank(self):
        from variants import variant
        for ch in range(1,6):
            queries=set()
            for seed in range(25):
                k,t=variant(ch,seed)
                self.assertEqual(t,variant(ch,seed)[1])
                self.assertIn(t['card'],DATA['lessons'][t['source']]['cards'])
                self.assertEqual(sum(s for s,_ in t['rubric']),10)
                queries.add(t['q'])
            self.assertGreater(len(queries),10)
        for args in [('5','39'),('4','43')]:
            cmd=['variants.py','--chapter',args[0],'--seed',args[1]]
            s=cli(*cmd,'--student');t=cli(*cmd)
            self.assertIn(s,t);self.assertNotIn('〔',s)
            self.assertIn('〔4 分〕',t)
    def test_variant_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            cli('variants.py','--seed','26','--student','--out',tmp)
            self.assertEqual([p.name for p in Path(tmp).iterdir()],['作业题.md'])
            student=(Path(tmp)/'作业题.md').read_text('utf8')
            self.assertIn('满分 50 分',student);self.assertNotIn('评分',student)
            cli('variants.py','--seed','26','--out',tmp,fail=True)
            self.assertFalse((Path(tmp)/'参考解与评分.md').exists())
    def test_plots_and_samples(self):
        import lesson_plots as lp
        for ch in range(1,6):
            a,fields,rows=lp.draw(ch)
            b=lp.draw(ch,True)[0]
            self.assertNotEqual(a,b)
            self.assertTrue(all(len(p)==len(fields) and all(map(math.isfinite,p)) for p in rows))
            self.assertFalse(ET.fromstring(b).findall('.//{*}polyline'))
            if ch>1:self.assertTrue(ET.fromstring(a).findall('.//{*}polyline'))
            if ch==2:self.assertAlmostEqual(rows[400][1],2)
            if ch==3:self.assertAlmostEqual(min(rows,key=lambda x:x[2])[0],44.08137,5)
            if ch==4:self.assertEqual(rows[48][1],0)
            if ch==5:self.assertAlmostEqual(max(r[1] for r in rows),103.2,3)
        with tempfile.TemporaryDirectory() as tmp:
            student=lp.write(Path(tmp),lp.TOPICS,True)
            self.assertEqual(len(student),5)
            self.assertTrue(all(p.name.endswith('-blank.svg') for p in student))
            with self.assertRaises(ValueError):lp.write(Path(tmp),lp.TOPICS,False)

if __name__=='__main__':unittest.main(verbosity=2)
