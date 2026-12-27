# 单凸包激励下的车身加速度

凸包高度 0.025 m，宽度 2 m，车速 10 m/s。凸包内 q=H[1−cos(2πut/w)]/2，其余为零。按 7A 第4页联立运动方程。全记录车身加速度 RMS 为 0.52297 m/s²，悬架动挠度绝对峰值 20.874 mm，相对动载绝对峰值 0.3112。按本模型未出现轮胎卸载。

![响应曲线](curve.svg)

本次为线性模型数值实验，采用零初态和固定步长四阶 Runge–Kutta 法，步长 0.001 s，时长 3.0 s。参数为教学输入，结果不代表实测。

[采样数据](series.csv)　[参数与结果](run.json)

从 Skill 根目录复算

```text
python scripts/simulate.py bump --set ms=300.0 mu=40.0 k=18000.0 kt=180000.0 c=1500.0 height=0.025 width=2.0 u=10.0 dt=0.001 time=3.0 --out rerun
```
