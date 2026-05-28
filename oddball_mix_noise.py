import random
import csv
import numpy as np
import os
from datetime import datetime
from psychopy import sound, core
from triggerboxHandler import TriggerBoxHandler, wait_with_escape

# ── 参数配置 ──────────────────────────────────────────────

STANDARD_FREQ   = 1000   # 标准纯音频率 Hz
TONE_DURATION   = 0.05   # 音时长 s
SAMPLE_RATE     = 44100
SOA             = 0.6    # stimulus onset asynchrony s
DEVIANT_RATIO   = 0.2    # 偏差音比例
N_TRIALS        = 200
MIN_STANDARD    = 3

TRIGGER_DUR_MS   = 10
TRIGGER_STANDARD = 1     # 纯音
TRIGGER_DEVIANT  = 2     # 噪声

import sys

def get_log_dir():
    if getattr(sys, 'frozen', False):
        # 打包后，exe 所在目录
        base = os.path.dirname(sys.executable)
    else:
        # 直接运行，脚本所在目录
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "logs")

LOG_DIR = get_log_dir()


# ── 生成音 ────────────────────────────────────────────────

def make_pure_tone(freq, duration, sample_rate=SAMPLE_RATE):
    """生成纯音"""
    t    = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    wave = np.sin(2 * np.pi * freq * t)
    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

def make_white_noise(duration, sample_rate=SAMPLE_RATE):
    """生成白噪声，时长和音量与纯音匹配"""
    wave = np.random.uniform(-1, 1, int(sample_rate * duration))
    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

# ── 生成trial序列 ─────────────────────────────────────────

def generate_sequence(n_trials, deviant_ratio, min_standard=3):
    sequence = []
    for i in range(n_trials):
        if len(sequence) < min_standard or sequence[-1] == 'deviant':
            sequence.append('standard')
        elif random.random() < deviant_ratio:
            sequence.append('deviant')
        else:
            sequence.append('standard')
    return sequence[:n_trials]

# ── 初始化 ────────────────────────────────────────────────
def main():
    handler       = TriggerBoxHandler(device="Dev1", line="port0/line0")
    standard_sound = make_pure_tone(STANDARD_FREQ, TONE_DURATION)
    deviant_sound  = make_white_noise(TONE_DURATION)

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file   = os.path.join(LOG_DIR, f"timbre_oddball_mix_noise_{timestamp}.csv")
    fieldnames = ['trial', 'type', 'onset_time', 'trigger_code']

    # ── 主程序 ────────────────────────────────────────────────

    sequence = generate_sequence(N_TRIALS, DEVIANT_RATIO, MIN_STANDARD)

    print(f"开始 timbre oddball（被动），共 {N_TRIALS} trials")
    print(f"标准音: {STANDARD_FREQ}Hz 纯音  偏差音: 白噪声")
    print(f"偏差音数量: {sequence.count('deviant')} / {N_TRIALS}")
    print("-" * 40)

    clock = core.Clock()

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, trial_type in enumerate(sequence):
            stim         = standard_sound if trial_type == 'standard' else deviant_sound
            trigger_code = TRIGGER_STANDARD if trial_type == 'standard' else TRIGGER_DEVIANT
            onset_time   = clock.getTime()

            stim.play()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            writer.writerow({
                'trial':        i + 1,
                'type':         trial_type,
                'onset_time':   f"{onset_time:.4f}",
                'trigger_code': trigger_code
            })

            print(f"Trial {i+1:3d} | {trial_type:8s} | t={onset_time:.3f}s")

            # ESC 检测
            if wait_with_escape(SOA - TRIGGER_DUR_MS / 1000):
                print("\n用户按下 ESC，返回主菜单")
                return


    print("-" * 40)
    print(f"实验结束，log 保存至 {log_file}")


if __name__ == "__main__":
    main()