import random
import csv
import numpy as np
import os
import sys
from datetime import datetime
from psychopy import sound, core
from triggerboxHandler import TriggerBoxHandler, wait_with_escape

# ── 参数配置 ──────────────────────────────────────────────

CHORD_FREQS     = [500, 1000, 2000]
TONE_DURATION   = 0.05
SAMPLE_RATE     = 44100

STANDARD_IOI    = 0.6
DEVIANT_IOI     = 0.9
DEVIANT_RATIO   = 0.2
N_TRIALS        = 200
MIN_STANDARD    = 3

TRIGGER_DUR_MS   = 10
TRIGGER_STANDARD = 1
TRIGGER_DEVIANT  = 2

# ── 路径 ──────────────────────────────────────────────────

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
LOG_DIR  = os.path.join(BASE_DIR, "logs")

# ── 生成和弦音 ────────────────────────────────────────────

def make_chord(freqs, duration, sample_rate=SAMPLE_RATE):
    t    = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    wave = sum(np.sin(2 * np.pi * f * t) for f in freqs)
    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

# ── 生成 trial 序列 ───────────────────────────────────────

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

# ── 主函数 ────────────────────────────────────────────────

def main():
    handler     = TriggerBoxHandler(device="Dev1", line="port0/line0")
    chord_sound = make_chord(CHORD_FREQS, TONE_DURATION)

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file   = os.path.join(LOG_DIR, f"chord_oddball_log_{timestamp}.csv")
    fieldnames = ['trial', 'type', 'ioi', 'onset_time', 'trigger_code']

    sequence = generate_sequence(N_TRIALS, DEVIANT_RATIO, MIN_STANDARD)

    print(f"开始 chord rhythm oddball，共 {N_TRIALS} trials")
    print(f"和弦频率: {CHORD_FREQS} Hz")
    print(f"标准 IOI: {STANDARD_IOI*1000:.0f}ms  偏差 IOI: {DEVIANT_IOI*1000:.0f}ms")
    print(f"偏差音数量: {sequence.count('deviant')} / {N_TRIALS}")
    print("-" * 40)

    clock = core.Clock()

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, trial_type in enumerate(sequence):
            ioi          = STANDARD_IOI if trial_type == 'standard' else DEVIANT_IOI
            trigger_code = TRIGGER_STANDARD if trial_type == 'standard' else TRIGGER_DEVIANT
            onset_time   = clock.getTime()

            chord_sound.play()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            writer.writerow({
                'trial':        i + 1,
                'type':         trial_type,
                'ioi':          ioi,
                'onset_time':   f"{onset_time:.4f}",
                'trigger_code': trigger_code
            })

            print(f"Trial {i+1:3d} | {trial_type:8s} | IOI={ioi*1000:.0f}ms | t={onset_time:.3f}s")

            # ESC 检测，同时等待 IOI
            if wait_with_escape(ioi - TRIGGER_DUR_MS / 1000):
                print("\n用户按下 ESC，返回主菜单")
                return

    print("-" * 40)
    print(f"实验结束，log 保存至 {log_file}")


if __name__ == "__main__":
    main()