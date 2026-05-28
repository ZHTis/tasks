import numpy as np
import csv
import os
import sys
import random
from datetime import datetime
from psychopy import sound, core
from triggerboxHandler import TriggerBoxHandler, wait_with_escape

# ── 参数配置 ──────────────────────────────────────────────

SAMPLE_RATE    = 44100
CARRIER_FREQ   = 1000
DURATION       = 1.0
N_TRIALS       = 160
ISI_RANGE      = (0.3, 0.6)
TRIGGER_DUR_MS = 10

# ── 路径 ──────────────────────────────────────────────────

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
LOG_DIR  = os.path.join(BASE_DIR, "logs")

# ── 包络条件定义 ───────────────────────────────────────────

CONDITIONS = {
    'AM_10Hz': {
        'type':         'AM',
        'mod_freq':     10,
        'trigger_code': 1,
        'desc':         'AM 10Hz 调制',
    },
    'AM_20Hz': {
        'type':         'AM',
        'mod_freq':     20,
        'trigger_code': 2,
        'desc':         'AM 20Hz 调制',
    },
    'AM_40Hz': {
        'type':         'AM',
        'mod_freq':     40,
        'trigger_code': 3,
        'desc':         'AM 40Hz 调制',
    },
    'AM_80Hz': {
        'type':         'AM',
        'mod_freq':     80,
        'trigger_code': 4,
        'desc':         'AM 80Hz 调制',
    },
    'ENV_sine': {
        'type':         'ENV',
        'shape':        'sine',
        'trigger_code': 5,
        'desc':         '正弦包络（慢起慢落）',
    },
    'ENV_square': {
        'type':         'ENV',
        'shape':        'square',
        'trigger_code': 6,
        'desc':         '方波包络（突起突落）',
    },
    'ENV_trapezoid': {
        'type':         'ENV',
        'shape':        'trapezoid',
        'trigger_code': 7,
        'desc':         '梯形包络（快起慢落）',
    },
    'ENV_exp_decay': {
        'type':         'ENV',
        'shape':        'exp_decay',
        'trigger_code': 8,
        'desc':         '指数衰减包络（冲击型）',
    },
}

# ── 包络生成函数 ───────────────────────────────────────────

def make_envelope(shape, n_samples):
    t = np.linspace(0, 1, n_samples)

    if shape == 'sine':
        return (1 + np.sin(2 * np.pi * t - np.pi / 2)) / 2

    elif shape == 'square':
        env  = np.ones(n_samples)
        ramp = int(n_samples * 0.005)
        env[:ramp]  = np.linspace(0, 1, ramp)
        env[-ramp:] = np.linspace(1, 0, ramp)
        return env

    elif shape == 'trapezoid':
        env  = np.ones(n_samples)
        rise = int(n_samples * 0.05)
        fall = int(n_samples * 0.20)
        env[:rise]  = np.linspace(0, 1, rise)
        env[-fall:] = np.linspace(1, 0, fall)
        return env

    elif shape == 'exp_decay':
        env  = np.exp(-5 * t)
        ramp = int(n_samples * 0.005)
        env[:ramp] = np.linspace(0, env[ramp], ramp)
        return env

    return np.ones(n_samples)

# ── 刺激生成 ───────────────────────────────────────────────

def make_stimulus(condition, duration=DURATION, sample_rate=SAMPLE_RATE):
    n       = int(sample_rate * duration)
    t       = np.linspace(0, duration, n, endpoint=False)
    carrier = np.sin(2 * np.pi * CARRIER_FREQ * t)

    if condition['type'] == 'AM':
        envelope = 1 + np.sin(2 * np.pi * condition['mod_freq'] * t)
        wave     = carrier * envelope
    elif condition['type'] == 'ENV':
        envelope = make_envelope(condition['shape'], n)
        wave     = carrier * envelope

    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

# ── 生成 trial 序列 ────────────────────────────────────────

def generate_sequence(conditions, n_trials):
    names     = list(conditions.keys())
    repeats   = n_trials // len(names)
    sequence  = names * repeats
    remainder = n_trials - len(sequence)
    sequence += random.sample(names, remainder)
    random.shuffle(sequence)
    return sequence

# ── 主函数 ────────────────────────────────────────────────

def main():
    handler = TriggerBoxHandler(device="Dev1", line="port0/line0")

    print("预生成刺激中...")
    stimuli = {name: make_stimulus(params) for name, params in CONDITIONS.items()}
    print("完成\n")

    for name, params in CONDITIONS.items():
        print(f"  [{params['trigger_code']}] {name:15s} | {params['desc']}")

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file   = os.path.join(LOG_DIR, f"envelope_seq_log_{timestamp}.csv")
    fieldnames = ['trial', 'condition', 'trigger_code', 'onset_time', 'isi']

    sequence = generate_sequence(CONDITIONS, N_TRIALS)
    counts   = {s: sequence.count(s) for s in CONDITIONS.keys()}
    print(f"\n共 {N_TRIALS} trials，分布: {counts}")
    print("-" * 40)

    clock = core.Clock()

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, cond_name in enumerate(sequence):
            params       = CONDITIONS[cond_name]
            trigger_code = params['trigger_code']
            isi          = round(random.uniform(*ISI_RANGE), 3)
            onset_time   = clock.getTime()

            stimuli[cond_name].play()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            writer.writerow({
                'trial':        i + 1,
                'condition':    cond_name,
                'trigger_code': trigger_code,
                'onset_time':   f"{onset_time:.4f}",
                'isi':          isi,
            })

            print(f"Trial {i+1:3d} | {cond_name:15s} | code={trigger_code} | t={onset_time:.3f}s")

            # ESC 检测，同时等待 DURATION + isi
            if wait_with_escape(DURATION + isi - TRIGGER_DUR_MS / 1000):
                print("\n用户按下 ESC，返回主菜单")
                return

    print("-" * 40)
    print(f"实验结束，log 保存至 {log_file}")


if __name__ == "__main__":
    main()