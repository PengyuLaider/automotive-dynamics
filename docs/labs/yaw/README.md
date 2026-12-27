# 转角阶跃下的横摆角速度

转角为 0.02 rad，车速 20 m/s。按 5B 第15页两式用正轴刚度列式，5A 第12页解析稳态为 0.103321 rad/s。末值为 0.103321 rad/s，绝对误差 7.04e-15 rad/s。末点接近解析值只核验本次积分，仍需看时程是否收敛。

![响应曲线](curve.svg)

本次为线性模型数值实验，采用零初态和固定步长四阶 Runge–Kutta 法，步长 0.002 s，时长 5.0 s。参数为教学输入，结果不代表实测。

[采样数据](series.csv)　[参数与结果](run.json)

从 Skill 根目录复算

```text
python scripts/simulate.py yaw --set m=1500.0 a=1.2 b=1.6 cf=80000.0 cr=80000.0 iz=2500.0 u=20.0 delta=0.02 dt=0.002 time=5.0 --out rerun
```
