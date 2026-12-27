# 六道图解例题

[返回首页](../README.md) · [先做题](../automotive-dynamics/references/practice.md) · [分步评分](../automotive-dynamics/references/answers.md) · [全部补图](../automotive-dynamics/references/figures.md)

以下复算命令在 `automotive-dynamics` 文件夹中运行。算例均为教学工况。图上显示的数值只对应本题参数。

## 轮胎的侧向余量

**Q2-04**　单轮法向载荷 4 kN，纵横向附着系数均为 0.8。制动已经用了 1.92 kN，转弯还需要 2.70 kN 侧向力，这只轮胎能同时满足吗？

圆形近似下，纵向力和侧向力是垂直分量。限制的是合力，半径为 3.20 kN。给定纵向力后，沿竖线向上读到圆弧即为侧向上限。

$$
|F_y|_{\max}=\sqrt{(0.8\times4)^2-1.92^2}=2.56\ \mathrm{kN}
$$

![制动转弯的附着圆](../automotive-dynamics/assets/figures/F2-02.svg)

2.70 kN 超出了 2.56 kN。若必须维持转弯需求，交换已知量与未知量，求得制动力幅值最多约 1.718 kN。纵横向系数不同时需要换成椭圆。

```text
python scripts/calc.py circle 4000 0.8 1920 --fy 2700
```

## 单挡减速比的上下限

**Q3-04**　最高转速 6000 r/min，峰值转矩 127.3 N·m，车轮半径 0.287 m，效率 0.92。目标车速 120 km/h，爬坡需要 2672.9 N。取单挡速比 5.6 合适吗？

最高转速限制了速比的上限。轮力需求限制了速比的下限。将所能提供的车速和轮力分别除以目标，两个比值都要达到 1。

$$
i \leq \frac{0.377 \times 6000 \times 0.287}{120}=5.410,\qquad
i \geq \frac{2672.9 \times 0.287}{127.3 \times 0.92}=6.550
$$

![传动比条件不相交](../automotive-dynamics/assets/figures/F3-02.svg)

区间没有交集。取 5.6 时，两项比值都小于 1。若改变电机参数或增加挡位，先重画边界，再查实际转速下的转矩和轮胎附着。

```text
python scripts/calc.py gearing 6000 0.287 120 2672.9 127.3 0.92
```

## 制动时哪一轴先到极限

**Q4-02**　水平路面，轴距 2.8 m，质心至前、后轴分别为 1.2 m 和 1.6 m，质心高 0.56 m。前轴制动力份额 0.65，两轴附着系数均为 0.50。忽略阻力与俯仰动态，能否无抱死地达到制动强度 0.50？

设 $z$ 为减速度大小与重力加速度之比，$\beta$ 为前轴制动力份额。分别用两轴的制动力除以动态法向载荷。

$$
\varphi_f=\frac{\beta z L}{b+zh},\qquad
\varphi_r=\frac{(1-\beta) z L}{a-zh}
$$

当 $z=0.50$ 时，前轴需要 0.4840，后轴需要 0.5326。要同时满足两轴，地面至少要提供两者中的较大值。这里路面只能提供 0.50。

![两轴需求与水平供给线](../automotive-dynamics/assets/figures/F4-02.svg)

沿横轴从小到大读，后轴先碰到供给线。令后轴需求等于 0.50，解得

$$
z_r=\frac{\mu a}{(1-\beta)L+\mu h}
=\frac{0.50\times1.2}{0.35\times2.8+0.50\times0.56}
\approx0.4762
$$

前轴对应的临界值约为 0.5195。**给定强度求最低路面需求，取较大者。给定路面求首次达到极限的强度，取较小的有效上限。** 后轴已饱和时，固定比例需求线不能代表后续实际地面力。

```text
python scripts/calc.py brake 1.2 1.6 0.56 0.65 0.5 0.5
```

## 不足转向与横摆响应

**Q5-01 与阶跃实验**　质量 1500 kg，质心至前后轴分别为 1.2 m、1.6 m，两轴侧偏刚度幅值均为 80000 N/rad。先判断转向特性，再取前轮转角 0.02 rad、车速 20 m/s，求稳态横摆角速度。

$$
K=\frac{m}{L^2}\left(\frac b{C_f}-\frac a{C_r}\right)
\approx0.00095663\ \mathrm{s^2/m^2}
$$

$K>0$，属于不足转向。特征车速约 32.33 m/s。稳态半径 $R=L(1+Ku^2)/\delta$ 约 193.57 m，于是 $r=u/R$ 约 0.103321 rad/s。

![阶跃响应曲线及理论稳态](../automotive-dynamics/assets/figures/F5-03.svg)

加入 2500 kg·m² 的横摆转动惯量，零初态下施加前轮转角阶跃。峰值约 0.10663 rad/s，发生在 0.486 s，末值与稳态解相符。前半秒的峰值和最终稳定值回答的是两个不同的问题。[查看完整 5 s 实验](labs/yaw/README.md)

```text
python scripts/calc.py steer 1500 1.2 1.6 80000 80000 20 0.02
python scripts/simulate.py yaw --out yaw-run
```

## 侧滑与离地的先后

**Q6-04**　轮距 1.60 m，质心高 0.80 m，横向附着系数 0.70。水平路面，无绊阻，采用刚体准静态模型。哪种约束先起作用？

$$
\mathrm{SSF}=\frac{B}{2h}=1,\qquad
|\mathrm{LTR}|=\frac{|a_y|/g}{\mathrm{SSF}}
$$

![几何外推与侧滑边界](../automotive-dynamics/assets/figures/F6-03.svg)

在 0.50 g 处，载荷转移率幅值为 0.50。继续增大侧向需求，先到 0.70 g 的附着边界。图中 1.00 g 是假设未侧滑时的几何离地门槛。动态悬架、瞬态输入、外部绊阻均超出本例。

```text
python scripts/calc.py roll 1.6 0.8 4.905 0.70
```

## 偏频与两阶主频率

**Q7-02**　簧上质量 300 kg、簧下质量 40 kg，悬架刚度 18000 N/m、轮胎刚度 180000 N/m。为何只算 $\sqrt{K/m_2}$ 得不到车身振动的准确低阶主频率？

固定车轮会得到车身偏频 1.233 Hz。让两个质量都能运动，令 $x=\omega^2$，无阻尼系统的特征方程为

$$
(K-m_2 x)(K+K_t-m_1 x)-K^2=0
$$

代入可得 $x^2-5010x+270000=0$。两根约为 54.485 和 4955.515，先开方，再除以 $2\pi$，得到 **1.175 Hz 和 11.204 Hz**。

![非簧载质量增加对高阶主频率的影响](../automotive-dynamics/assets/figures/F7-01.svg)

保持其余参数不变，车轮质量增加到 60 kg，高阶主频率降至 9.150 Hz。若要看带阻尼的车身响应，可进一步做[过单凸包实验](labs/bump/README.md)，并在相同时间窗比较均方根。

```text
python scripts/calc.py ride 300 40 18000 180000
python scripts/calc.py ride 300 60 18000 180000
```
