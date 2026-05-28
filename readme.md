# Auditory Stimuli Task Library

一套基于 PsychoPy + NI USB-6501 的听觉刺激范式，适用于神经电生理（侵入式皮层记录）实验。

---

## 环境要求

- PsychoPy standalone（v2026 或以上）
- NI USB-6501 + NI-DAQmx 驱动
- Python 包：`nidaqmx`、`numpy`、`scipy`

安装依赖：
```powershell
& "C:\Program Files\PsychoPy\python.exe" -m pip install nidaqmx numpy scipy
```

---

## 文件说明

| 文件 | 范式 | 偏差维度 | 说明 |
|------|------|----------|------|
| `oddball_classic.py` | 经典 oddball | 频率 | 标准音 1000Hz，偏差音 1500Hz，纯音 |
| `oddball_mix_chord.py` | 混音 oddball | 节律/时间 | 和弦刺激，标准/偏差 IOI 不同 |
| `oddball_mix_noise.py` | 音色 oddball | 音色 | 标准音纯音，偏差音白噪声，被动范式 |
| `oddball_rand_seq.py` | 随机序列 | 无结构 | 纯音/和弦/噪声随机混合，时长 500-1000ms |
| `oddbell_bird.py` | 鸟叫 oddball | 鸟种 | 5种合成鸟叫作为不同条件 |
| `assr_click_train.py` | ASSR | — | 40Hz 和 80Hz click train，多 block |
| `assr_multifreq.py` | IHS Multi-Frequency ASSR | — | 双载波 AM 叠加（500Hz×40Hz + 2000Hz×80Hz） |
| `envelope_discrimination.py` | 包络辨别 | 包络形状/AM频率 | 8种包络条件，1s 离散 trial |

---

## 如何运行

### 方法一：PsychoPy Runner（推荐）
1. 打开 PsychoPy
2. 在 Runner 列表中找到对应脚本
3. 点击 **运行** 按钮

### 方法二：VSCode / 命令行
```powershell
& "C:\Program Files\PsychoPy\python.exe" oddball_classic.py
```

---

## 如何更改参数

每个脚本顶部都有 `# ── 参数配置 ──` 区域，直接修改即可，无需改动其他代码。

### 通用参数（所有脚本）

```python
N_TRIALS       = 200       # 总 trial 数
DEVIANT_RATIO  = 0.2       # 偏差音比例（oddball 类）
SOA            = 0.6       # 刺激间隔 s
TRIGGER_DUR_MS = 10        # TTL 脉冲时长 ms
LOG_DIR        = r"C:\..." # log 保存路径
```

### 各脚本特有参数

**oddball_classic.py**
```python
STANDARD_FREQ = 1000   # 标准音频率 Hz
DEVIANT_FREQ  = 1500   # 偏差音频率 Hz
TONE_DURATION = 0.05   # 音时长 s
```

**oddball_mix_chord.py**
```python
CHORD_FREQS   = [500, 1000, 2000]  # 和弦频率组合
STANDARD_IOI  = 0.6                # 标准音间隔 s
DEVIANT_IOI   = 0.9                # 偏差音间隔 s
```

**oddball_mix_noise.py**
```python
STANDARD_FREQ = 1000   # 标准纯音频率 Hz
# 偏差音固定为白噪声，时长与标准音一致
```

**oddball_rand_seq.py**
```python
PURE_TONE_FREQS  = [500, 800, 1000, ...]      # 单音频率池
CHORD_COMBOS     = [[500,1000,2000], ...]      # 和弦组合池
DURATION_OPTIONS = [500, 600, 700, 800, 900, 1000]  # 时长池 ms
ISI_RANGE        = (0.1, 0.3)                 # 随机间隔范围 s
```

**oddbell_bird.py**
```python
BIRD_SPECIES = {
    'warbler': { 'freq_start': 3000, 'freq_end': 6000, ... },
    ...
}
# 修改 freq_start/freq_end 改变音调范围
# 修改 n_syllables 改变音节数
# 修改 duration_ms 改变每个音节时长
```

**assr_click_train.py**
```python
MOD_FREQS      = [40, 80]  # 调制频率 Hz
BLOCK_DURATION = 60        # 每 block 时长 s
N_BLOCKS       = 6         # 总 block 数
IBI            = 5         # block 间休息 s
```

**assr_multifreq.py**
```python
CARRIER_1  = 500    # 低频载波 Hz
MOD_FREQ_1 = 40     # 低频调制频率 Hz
CARRIER_2  = 2000   # 高频载波 Hz
MOD_FREQ_2 = 80     # 高频调制频率 Hz
```

**envelope_discrimination.py**
```python
# 在 CONDITIONS 字典中增删条件
# 每种条件包含 type / mod_freq / shape / trigger_code / desc
```

---

## NI USB-6501 设置

无设备时自动进入**模拟模式**，打印"模拟发送"，实验逻辑正常运行。

有设备时修改：
```python
handler = TriggerBoxHandler(device="Dev1", line="port0/line0")
# device: NI MAX 中显示的设备名
# line:   输出通道，格式 port/line
```

Trigger code 对应关系见各脚本顶部注释。

---

## Log 文件

每次运行自动生成带时间戳的 CSV，保存至 `LOG_DIR`：

```
oddball_log_20260526_143022.csv
```

字段包含：trial 编号、刺激类型、onset 时间、trigger code 等，可直接用于对齐电生理数据。

---

## 依赖模块

所有脚本依赖同目录下的 `triggerbox.py`，请勿移动或删除。
