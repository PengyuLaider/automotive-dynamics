# 汽车动力学学习指南

[首页](../README.md) · [分章抽背](recall.md) · [原创题册](../automotive-dynamics/references/practice.md) · [分步解答](../automotive-dynamics/references/answers.md) · [分册索引](page-index.md)

第一次学可以先弄清一只轮胎能提供多少力，再研究整车需要多少力、如何在各轮之间分配。做错题复盘时，从下面的问题进入章节，用卡号定位公式，关掉解答后重画一次图。

## 发展与坐标系

[8 张知识卡](../automotive-dynamics/references/chapters/1.md) · [第一章逐页问题](../automotive-dynamics/references/latest/1.md) · [速度分解底图](../automotive-dynamics/assets/latest/N1-blank.svg)

用 K1-05 区分车头方位和地速方向，K1-06 把速度投影到车体轴，K1-07 用匀速圆周运动核对基底转动项。试着只用一段轨迹解释车头方向，再列出还缺的观测量。

新版各章另有[逐页提问、原页算例与五组图](../automotive-dynamics/references/latest-guide.md)。学完可做[五章综合练习](assignments/latest-worksheet.md)，再看[评分稿](assignments/latest-key.md)。

## 地面轮胎力学

[23 张知识卡与 10 条随堂讲评](../automotive-dynamics/references/chapters/2.md) · [附着圆练习](../automotive-dynamics/assets/exam/F2-02.svg)

先说清研究对象。轮心约束、轮胎对地的作用和地面对轮胎的反作用不能随手代换。再看轮缘速度与轮心速度，验证静止、纯滚动和抱死三个极端。K2-05 处理正负号，K2-07 处理每度与每弧度，K2-10 处理同时制动和转弯。

**检验理解**　如果纵向力已用掉上限的 80%，圆形包络下还能用多少侧向力？画直角三角形再核对 Q2-04。

## 汽车驱动动力学

[34 张知识卡与 9 条随堂讲评](../automotive-dynamics/references/chapters/3.md) · [传动比练习](../automotive-dynamics/assets/exam/F3-02.svg)

从驱动源转矩沿传动系算到轮边，逐项减去滚阻、风阻和坡阻。加速时考虑旋转惯量，匀速时用功率再算一遍。看 K3-12 时，把爬坡和极速各自允许的传动比区间先画在同一条数轴上。算能耗时，先给每一笔电量标明方向和测量端。

**检验理解**　电机最高转速上调，哪些速比边界会改变？只提高转速上限能否保证高速时仍有足够轮力？

## 汽车制动动力学

[26 张知识卡与 10 条随堂讲评](../automotive-dynamics/references/chapters/4.md) · [利用附着练习](../automotive-dynamics/assets/exam/F4-02.svg)

先按 K4-02 求动态轴荷。给定制动强度时，逐轴求需求再比较可用附着。给定路面时，分别解出两轴达到极限的强度。画完 K4-05 的需求曲线，再回到 K4-04 看首个交点之后实际地面力的变化。

**检验理解**　如果只改变前制动力比例，动态轴荷会不会变？要保持整车减速度相同，这个问题还隐含什么前提？

## 汽车操纵动力学

[27 张知识卡与 10 条随堂讲评](../automotive-dynamics/references/chapters/5.md) · [转角阶跃实验](labs/yaw/README.md)

从侧向合力和横摆力矩列两式。先求恒定转角下的半径和横摆角速度，再看阶跃初段、峰值与收敛。K5-03、K5-06、K5-09 分别解决转向性质、稳态增益和过渡过程。K5-11 用复根模长和虚部各算一次频率。

**检验理解**　K 为负时先验什么条件才能使用稳态结果？已知车身侧偏角时，能否把它直接当作前轮转角？

## 汽车侧倾动力学

[11 张知识卡与 11 条随堂讲评](../automotive-dynamics/references/chapters/6.md) · [载荷转移练习](../automotive-dynamics/assets/exam/F6-01.svg)

先估计车身侧倾角，再把弹性侧倾力矩分给前、后轴。K6-05 区分单侧轮荷变化与两轮差值，K6-06 解释为什么加硬前稳定杆会同时改变前轴分担和整车侧倾。到 K6-10 再比较附着边界与几何离地门槛。

**检验理解**　两轴总角刚度增量相同，分别加在前后轴上，车身侧倾角和前轴轮荷差各有什么变化？

## 乘载动力学

[10 张知识卡与 2 条随堂讲评](../automotive-dynamics/references/chapters/7.md) · [单凸包实验](labs/bump/README.md)

从静平衡位置起算位移，先写车身与车轮两式并检查内部力抵消。用 K7-02 对比偏频和两阶主频率，再按 K7-06 比较车身加速度、悬架行程与轮胎动载。做阻尼对比要统一输入和统计区间。

**检验理解**　同一辆车换不同速度过相同凸包，输入持续时间如何改变？为什么单次凸包响应不能用正弦稳态峰值直接除以根号二？

## 跨章复习

- **弯中制动**　从前后轴荷出发，分左右轮荷，逐轮核附着余量，再算横摆力矩。缺少左右载荷时把均分写成近似。
- **电驱与回收**　把电机、电池和轮胎三个限制换算到轮边再取允许回收量。摩擦制动补足目标，最后回到电池端核能量。
- **不平路上的制动**　先看轮胎法向载荷时程，再看瞬时制动需求。某时刻的最小轮荷不能直接由全段均方根推得。

[12 个错解诊断](../automotive-dynamics/references/tutoring.md) · [41 组符号与单位](../automotive-dynamics/references/symbols.md) · [作业与报告写法](../automotive-dynamics/references/assignments.md)
