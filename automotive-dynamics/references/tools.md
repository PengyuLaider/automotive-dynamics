# 离线工具用法

示例相对本 Skill 根目录运行。可改为脚本绝对路径。Python 3.10 及以上，建议 UTF-8。基础检索、复算、仿真、Markdown 作业只用标准库。首次使用检查解释器，避免误用旧版 Python。

## 检索

```text
python scripts/knowledge.py source-status
python scripts/knowledge.py outline --chapter 5
python scripts/knowledge.py search "甩尾 后轴"
python scripts/knowledge.py symbols β
python scripts/knowledge.py get K5-03 --follow
python scripts/knowledge.py review --section 5.3 --student
python scripts/knowledge.py review K5-03 --student --follow-only
python scripts/knowledge.py quiz --chapter 4 --student
python scripts/knowledge.py get S4B-23
python scripts/knowledge.py source-search "利用附着" --chapter 4
python scripts/knowledge.py questions --chapter 7 --student
python scripts/knowledge.py grade Q4-02 3 2 3
```

- K 是知识卡，Q 是自编题，S 是原页随堂题，末尾为原页号。按内容归入章节，4A 开头可查到第三章题，5B 开头有第四章题，6A 开头有第五章题。题库 `--chapter` 按内容，`source-search --chapter` 按文件。找原题指明文件分册和物理页，避免把相同主题的题混在一起。检索含近似匹配，请看标题和内容再判断。
- 公开版可直接检索页签、讲义与题目。只有自备同版原件时才能查整页，--ocr 还需本地的原页索引。脚本从当前目录或项目 Skill 向上找，另可 `--root "含老版本PPT的目录"`。原页命令示例为 `python scripts/knowledge.py source-page 4B:23 --out 临时题图.png --root 课程根目录`。查原图需要 pypdfium2 与 Pillow，指定新 PNG 路径，核实文件指纹后才提取。若无原件，页签只可定位，不能假装读过该页图文。学生端看随堂原题时用题图，讲评在答后单独出。
- `database/course.json` 含 chapters、docs、pages、cards、quiz、problems，没 Python 时按编号读取。随堂选择题无公布答案，讲评按读图独立推理。多选题有歧义时逐个辨析选项并说明假设。不要据练习量声称考试频率。

## 按笔记复习和作图

材料顺序、推导与出题入口见[轮胎、驱动与制动复习](longitudinal-review.md)。数据库 notes 存放图序与原课件页、知识卡、自拟题的关系。图序区分 A 与 B，A01、A02 分别为封面与提纲，没有对应 PDF 页。--student 默认只显示一问，--limit 可多取。

```text
python scripts/knowledge.py notes B --chapter 4
python scripts/knowledge.py notes A02 --student --limit 10
python scripts/knowledge.py notes B20 --follow
python scripts/balance.py --example ev --out 电车三图
python scripts/balance.py --config 电车三图/vehicle.json --student --out 电车底图
```

## 复算示例

每一行参数都是示例。先运行 `python scripts/calc.py 子命令 --help` 核单位。除特别标注，均为 m、s、kg、N、rad 的 SI 单位。几何距离 a、b 均取正。未验项目另行核算。

```text
python scripts/calc.py inertia 1200 0.3 4 0.25 12 0.90 3300 300
python scripts/calc.py reserve 72 1800 120 15000 0.012 0.90
python scripts/calc.py evpoint 30 7 0.30 0.90 160 1500 6000 3000
python scripts/calc.py evcase
python scripts/calc.py mfdd 72 18 13 38
python scripts/calc.py slip 18 48 0.30
python scripts/calc.py circle 4000 0.8 1920 --fy 2700
python scripts/calc.py drive 1500 20 0.012 0.60 1.2 120 8 0.9 0.30
python scripts/calc.py gearing 6000 0.287 120 2672.9 127.3 0.92
python scripts/calc.py energy 16 3 1 80
python scripts/calc.py brake 1.2 1.6 0.56 0.65 0.5 0.5
python scripts/calc.py stop 20 8 --delay 0.1 --rise 0.4 --reaction 0.8
python scripts/calc.py blend 5000 0.7 2800 2200
python scripts/calc.py steer 1500 1.2 1.6 80000 80000 20 0.02
python scripts/calc.py poles -1.486 1.668
python scripts/calc.py roll 1.6 0.8 4.905 0.7
python scripts/calc.py bar 60000 40000 4000 1.6 1.6
python scripts/calc.py ride 300 40 18000 180000
python scripts/calc.py response 300 40 18000 180000 1500 2 0.01
```

- reserve、evpoint、mfdd 的速度都用 km/h。inertia 用理论轮边力与总速比。evcase 只复核课件实例一。evpoint 超过最高转速时不返回虚构的轮力。MFDD 的起止行程都是同一起点下的读数，单位 m。
- brake 的 z 为正减速度除以 g。未给质量仅列轴荷占比，添加 `--m 1500 --g 9.81` 后才给绝对轴荷。limit 表示最先达到的边界。feasible 指令按不超过附着上限含等号判断。stop 分开给近似值、线性建压积分值和含反应的停车距离。
- steer 使用正的整轴刚度幅值。输入带符号负斜率时先取相反数，保持物理方向一致。正前轮转角为左转，角度用 rad。roll 的 LTR_demand 为刚体模型外推需求，超过接地边界时停止对真实轮荷的推断。
- ride 求无阻尼主频率。response 是有阻尼稳态简谐响应，amp 为位移峰值。随机路谱不能当作单频峰值。
- 计算器只核对所列模型。题目给出不同工况、约定或更完整受力时重新列式并编程。

## 可重复实验

```text
python scripts/simulate.py yaw --set u=20 delta=0.02 cf=80000 cr=80000 --out 试验A
python scripts/simulate.py bump --set c=1500 width=2 u=10 --out 试验B
```

yaw 输入为 t=0 时前轮角阶跃，m、a、b、cf、cr、iz、u、delta、dt、time 分别为整车质量、质心至前后轴距离、整轴刚度幅值、横摆惯量、车速、前轮角、步长和时长。横向加速度用 u(β̇+r)。bump 使用四分之一车，ms、mu、k、kt、c 为簧上与簧下质量、悬架与轮胎刚度、悬架阻尼。height 和 width 是单凸包的高度及长度。时间单位 s。车身向上为正，轮胎相对动载按 Kt(z1−q)/G 定义，接地按法向力 G−Kt(z1−q)>0 检查。

每个实验会写入实际参数 run.json、数值时程 series.csv、曲线 curve.svg 和实验小结。验收采用 dt 减半比较同一时刻，阶跃另对照解析稳态。含瞬态的 RMS 按整个记录等间隔样本计算，比较时固定窗口。模型未包含轮胎饱和、悬架限位或离地后运动。
