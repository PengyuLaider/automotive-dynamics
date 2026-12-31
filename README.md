<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/cover-compact.jpg">
  <img src="docs/assets/cover.jpg" alt="汽车动力学 · 课程答疑、计算与仿真" width="100%">
</picture>

**汽车动力学**是一套面向车辆工程学生与教师的中文课程资料和 Codex Skill。可以带着题图查推导，沿着曲线检查自己的解法，也可以导出可编辑的 Word 作业，或改变车辆参数重跑数值实验。

[开始使用](#开始使用) · [七章导读](docs/course-guide.md) · [六道图解例题](docs/worked-examples.md) · [18 组补图练习](automotive-dynamics/references/figures.md) · [原创题册](automotive-dynamics/references/practice.md) · [分步解答](automotive-dynamics/references/answers.md) · [逐页主题](docs/page-index.md)

**新版五章**　[从 264 个逐页问题开始](automotive-dynamics/references/latest-guide.md)。第一章补上坐标系和运动学，第二至五章逐页对照旧版。每章各有一组[解析图、底图与数据](automotive-dynamics/references/latest-guide.md#五章补图练习)。可直接做[新版五章 100 分卷](docs/assignments/latest-worksheet.md)，答后按[分项评分](docs/assignments/latest-key.md)复核。

**纵向动力学专题**　[轮胎、驱动与制动的看图复习](automotive-dynamics/references/longitudinal-review.md)把两篇复习笔记的 33 张课件图与课程物理页逐一对应，补入 15 张知识卡、10 道新题和 5 个复算命令。[油车与电车三图](#动力性三图) · [100 分专题题面](docs/assignments/review-worksheet.md) · [参考答案与分步评分](docs/assignments/review-key.md)

## 开始使用

**直接读资料**　从下面的七章讲义选一个问题，先做[抽背与追问](docs/recall.md)，再对照[常见错解](automotive-dynamics/references/tutoring.md)。阅读和下载作业样例无需安装软件。

**使用课程智能体**　下载或克隆仓库，用 Codex 打开仓库根目录，项目入口为 [AGENTS.md](AGENTS.md)。也可以只把仓库内的整个 `automotive-dynamics` 文件夹复制到项目的 `.agents/skills/` 或个人的 `~/.codex/skills/` 下。在新对话中使用 `$automotive-dynamics`。

> `$automotive-dynamics`　我把两轴的利用附着系数取了较小值，老师说不对。请从我的手稿找第一处错误，画出前后轴曲线，再换一个路面系数考我。

> `$automotive-dynamics`　从第三至五章各出一道计算题，做成 30 分的 Word 作业。学生版只放题面，教师版给出分步评分和可编辑公式。

> `$automotive-dynamics`　把单凸包实验的阻尼从 1500 改到 2500 N·s/m，在同一个 3 秒时间窗比较车身加速度、悬架行程和轮胎动载。附参数、曲线和 CSV。

## 看一道例题

**路面附着系数为 0.50，制动强度能否无抱死地达到 0.50？**

设轴距 2.8 m，质心距前轴 1.2 m、高 0.56 m，前轴制动力份额固定为 0.65。在水平路面上忽略行驶阻力和俯仰动态，目标强度下前轴需要 **0.4840**，后轴需要 **0.5326**。后轴先到极限，临界制动强度约为 **0.4762**。

![固定制动力分配下两轴所需附着系数与路面供给的交点](automotive-dynamics/assets/figures/F4-02.svg)

图中蓝色水平线代表路面能提供的附着。沿横轴向右，先碰到它的是后轴的橙色曲线。把问题换成“要达到这个强度，路面至少要多好”，就要取两轴需求的较大值。

[看完整推导与复算](docs/worked-examples.md#制动时哪一轴先到极限) · [下载无答案底图](automotive-dynamics/assets/exam/F4-02.svg) · [查制动讲义](automotive-dynamics/references/chapters/4.md)

## 动力性三图

**五挡车的转速允许它跑到 194.39 km/h，为什么图上只能读到约 184.69 km/h？** 在这组教学参数下，五挡的轮边力先与阻力相等。对照黑点所在车速，轮端功率余量和动力因数余量也同时归零。

![五挡燃油车在同一速度轴上的力、功率与动力因数曲线](docs/labs/ice/balance.svg)

换到另一组电机参数，电动车在 127.24 km/h 时仍有约 869 N 轮力余量，但已达最高转速。可以先下载底图，用相同参数作图，再打开解析核对结果。

| 教学工况 | 题给参数 | 补图 | 解析 | 逐点数据 |
| --- | --- | --- | --- | --- |
| 多挡燃油车 | [转矩曲线与五个速比](docs/labs/ice/vehicle.json) | [学生底图](docs/labs/ice/blank.svg) | [三图对照](docs/labs/ice/balance.svg) | [CSV](docs/labs/ice/points.csv) |
| 单挡电动车 | [电机工作区与速比](docs/labs/ev/vehicle.json) | [学生底图](docs/labs/ev/blank.svg) | [三图对照](docs/labs/ev/balance.svg) | [CSV](docs/labs/ev/points.csv) |

**另一道课件例题的复算**　3N 第 62 页与 3B 第 20 页按 120 km/h、562.44 N 和传动效率 0.92 求得的电机轴功率约为 20.38 kW，与该页所列 13.52 kW 有差异。可用 `python scripts/calc.py evcase` 复核力与功率两种算法，再看[电机匹配的完整复算](automotive-dynamics/references/longitudinal-review.md)。

## 新版课堂题

**车速越低，电动车一定越省电吗？**　在同一路段，15 km/h 匀速工况的电池功率只有 2.22 kW，45 km/h 则为 4.38 kW。若一直开着 1.5 kW 的附件，慢行耗时更长，每公里反而多用约 51 Wh。关掉附件，再看虚线怎样变化。

![两种附件工况的单位里程电耗曲线](automotive-dynamics/assets/latest/N3.svg)

[给学生的底图](automotive-dynamics/assets/latest/N3-blank.svg) · [逐点数据](automotive-dynamics/assets/latest/N3.csv) · [公式与假设](automotive-dynamics/references/latest-guide.md) · [第三章逐页问题](automotive-dynamics/references/latest/3.md)

> `$automotive-dynamics`　先按 3N 第 49 页考我。等我回答后，按 10 分制指出漏掉的条件，再用卷号 39 换一组参数。

## 七章课程

| 章节讲义 | 做题时先问自己 | 图解例题 |
| --- | --- | --- |
| [一　汽车动力学的发展概况](automotive-dynamics/references/chapters/1.md) | 地速方向和车头方位跨过 ±180°，如何求质心侧偏角？ | [地速分解](automotive-dynamics/assets/latest/N1.svg) |
| [二　地面轮胎力学](automotive-dynamics/references/chapters/2.md) | 制动用了 80% 的纵向附着，侧向还剩多少？ | [附着圆](docs/worked-examples.md#轮胎的侧向余量) |
| [三　汽车驱动动力学](automotive-dynamics/references/chapters/3.md) | 最高车速与爬坡能力有共同可用的速比吗？ | [单挡速比](docs/worked-examples.md#单挡减速比的上下限) |
| [四　汽车制动动力学](automotive-dynamics/references/chapters/4.md) | 先抱死的车轴由哪些量决定？ | [利用附着](docs/worked-examples.md#制动时哪一轴先到极限) |
| [五　汽车操纵动力学](automotive-dynamics/references/chapters/5.md) | 车速不变，横摆峰值为什么高于稳态值？ | [横摆响应](docs/worked-examples.md#不足转向与横摆响应) |
| [六　汽车侧倾动力学](automotive-dynamics/references/chapters/6.md) | 侧滑与车轮离地，哪个门槛先到？ | [载荷转移](docs/worked-examples.md#侧滑与离地的先后) |
| [七　乘载动力学](automotive-dynamics/references/chapters/7.md) | 释放车轮自由度，固有频率如何改变？ | [双质量系统](docs/worked-examples.md#偏频与两阶主频率) |

新版第一至五章有 5 组补图，原图册第二至七章有 18 组。学完可用 [139 个主问和 139 个追问](docs/recall.md) 检查掌握情况。遇到 β、K、侧偏刚度等重名或正负号容易混淆的记号，查[符号与单位](automotive-dynamics/references/symbols.md)。

## 作业与讲评

[62 道原创题](automotive-dynamics/references/practice.md)按章编排，配 [186 个评分项](automotive-dynamics/references/answers.md)。下列综合作业从驱动、制动、操纵三章各选一题。学生卷与参考解分开，Word 答案里的分式可以编辑。

| 30 分综合作业 | 直接阅读 | 编辑与打印 |
| --- | --- | --- |
| 学生版 | [题目](docs/assignments/worksheet.md) | [下载 Word 题面](docs/assignments/worksheet.docx?raw=true) |
| 教师版 | [分步解与评分](docs/assignments/solutions.md) | [下载 Word 答案](docs/assignments/solutions.docx?raw=true) |

还可以用[自拟题模板](automotive-dynamics/assets/自拟作业.json)换题。视频讲解、仿真报告、论文和研究汇报的组织方法见[课程作业指南](automotive-dynamics/references/assignments.md)。

## 两个数值实验

**前轮转角阶跃**　20 m/s 下施加 0.02 rad 阶跃，解析稳态为 0.103321 rad/s。约 0.332 s 首次达到稳态值，0.486 s 出现首峰。峰值为稳态的 103.20%，相对超出 3.20%。[实验小结](docs/labs/yaw/README.md) · [参数与结果](docs/labs/yaw/run.json) · [2501 行采样数据](docs/labs/yaw/series.csv)

![转角阶跃的初段响应与解析稳态](automotive-dynamics/assets/figures/F5-03.svg)

**四分之一车过单凸包**　车速 10 m/s，凸包高 25 mm、宽 2 m。下图为前 1.2 s，完整 3 s 车身加速度均方根为 0.52297 m/s²。[实验小结](docs/labs/bump/README.md) · [参数与结果](docs/labs/bump/run.json) · [3001 行采样数据](docs/labs/bump/series.csv)

![车身垂向加速度时程](automotive-dynamics/assets/figures/F7-03.svg)

两个实验都从零初态出发，以固定步长四阶 Runge–Kutta 法积分。数据来自教学模型，使用时注意轮胎饱和、悬架限位与离地等适用边界。

## 查阅数据库

[课程数据库](automotive-dynamics/database/course.json)收录 139 张知识卡、52 处随堂题定位和讲评、62 道原创题及 653 个页面主题。同题异版按原页分别保留。新版两道选择题和旧版相对应，另有一道主观题。K 代表知识卡，S 对应随堂题所在页，Q 代表原创题，F 对应配套图。可按章节、关键词、符号或题号检索。

以下命令从仓库根目录开始。Python 3.10 及以上即可运行检索、33 类复算、曲线绘制、仿真与 Markdown 出题。Word 导出另需 `python-docx`。脚本的其他选项和单位见[工具手册](automotive-dynamics/references/tools.md)。

```bash
cd automotive-dynamics
python scripts/knowledge.py lesson 3N:49 --student
python scripts/knowledge.py lesson 5B:31
python scripts/variants.py --chapter 5 --seed 39 --student
python scripts/lesson_plots.py --out latest-test
python scripts/calc.py economy 15 150 .60 .90 --aux 1.5
python scripts/calc.py trailer 80 40 40 12
python scripts/knowledge.py search "利用附着系数"
python scripts/knowledge.py get K5-03 --follow
python scripts/knowledge.py review --section 5.3 --student
python scripts/knowledge.py symbols β
python scripts/knowledge.py notes B05
python scripts/knowledge.py notes A02 --student --limit 10
python scripts/calc.py evcase
python scripts/calc.py mfdd 72 18 13 38
python scripts/balance.py --example ice --out ice-test
python scripts/balance.py --example ev --out ev-test
python scripts/calc.py brake 1.2 1.6 0.56 0.65 0.5 0.5
python scripts/figures.py --id F4-02 --student --out blank-brake
python scripts/work.py --ids Q3-02 Q4-01 Q5-02 --out homework
python scripts/simulate.py yaw --out yaw-test
python scripts/simulate.py bump --out bump-test
python tests/test_skill.py
```

要制作 Word 版，可在装好 `python-docx` 后运行 `python scripts/work.py --chapter 6 --docx --out chapter6`。重新导出时换一个新目录。测试覆盖检索、分项评分、题解分离、图与数据一致性、计算边界及步长减半复核。

## 资料出处与范围

本项目依据《汽车动力学》新版第一至五章、旧版第二至七章及利用附着专题整理，共 18 份、653 个物理页。新版和旧版分别为 264 页和 389 页。讲义、图、练习和推导可直接使用。随堂题只收录主题、来源页和独立讲评，未取得官方答案。历年试卷、原课件、课件截图及识别全文未收入。

有同版原件时，可按[分册索引](docs/page-index.md)核对文件名和 PDF 物理页，再用 `source-status` 校验版本。提取指定页需本地安装 `pypdfium2` 和 `Pillow`。第二章下抛试验、第三章高速功率和速比、第四章列车辕杆力、第五章特征式与复极点算例均在讲义中区分了材料表述和复算结果。

[课程智能体](AGENTS.md) · [Skill 入口](automotive-dynamics/SKILL.md) · [工具源码](automotive-dynamics/scripts) · [回归测试](automotive-dynamics/tests/test_skill.py)
