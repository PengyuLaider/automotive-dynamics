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
        self.assertCountEqual(qs,[k for k,v in DATA['pages'].items() if '选·' in v])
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
                self.assertTrue((f.parent/dest).is_file(),(f,dest))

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

if __name__=='__main__':unittest.main(verbosity=2)
