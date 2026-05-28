import random
import csv
import numpy as np
import os
import sys
from datetime import datetime
from psychopy import sound, core
from triggerboxHandler import TriggerBoxHandler, wait_with_escape

# ── 参数配置 ──────────────────────────────────────────────

SAMPLE_RATE     = 44100

PURE_TONE_FREQS = [500, 800, 1000, 1200, 1500, 2000]

CHORD_COMBOS = [
    [500, 1000, 2000],
    [600, 1200, 2400],
    [400, 800, 1600],
    [500, 750, 1000],
]

DURATION_OPTIONS = [500, 600, 700, 800, 900, 1000]

ISI_RANGE      = (0.1, 0.3)
N_TRIALS       = 150
TRIGGER_DUR_MS = 10

TRIGGER_TONE  = 1
TRIGGER_CHORD = 2
TRIGGER_NOISE = 3

# ── 路径 ──────────────────────────────────────────────────

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
LOG_DIR  = os.path.join(BASE_DIR, "logs")

# ── 生成音 ────────────────────────────────────────────────

def make_pure_tone(freq, duration_ms, sample_rate=SAMPLE_RATE):
    duration = duration_ms / 1000
    t    = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    wave = np.sin(2 * np.pi * freq * t)
    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

def make_chord(freqs, duration_ms, sample_rate=SAMPLE_RATE):
    duration = duration_ms / 1000
    t    = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    wave = sum(np.sin(2 * np.pi * f * t) for f in freqs)
    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

def make_white_noise(duration_ms, sample_rate=SAMPLE_RATE):
    duration = duration_ms / 1000
    wave = np.random.uniform(-1, 1, int(sample_rate * duration))
    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

# ── 生成杂乱序列 ──────────────────────────────────────────

def generate_random_sequence(n_trials):
    sequence = []
    for _ in range(n_trials):
        stim_type   = random.choice(['tone', 'chord', 'noise'])
        duration_ms = random.choice(DURATION_OPTIONS)

        if stim_type == 'tone':
            freq  = random.choice(PURE_TONE_FREQS)
            param = f"{freq}Hz"
        elif stim_type == 'chord':
            freqs = random.choice(CHORD_COMBOS)
            param = f"{freqs}Hz"
            freq  = freqs
        else:
            param = "white_noise"
            freq  = None

        sequence.append({
            'type':        stim_type,
            'freq':        freq,
            'param':       param,
            'duration_ms': duration_ms,
        })
    return sequence

# ── 主函数 ────────────────────────────────────────────────

def main():
    handler = TriggerBoxHandler(device="Dev1", line="port0/line0")

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file   = os.path.join(LOG_DIR, f"random_seq_log_{timestamp}.csv")
    fieldnames = ['trial', 'type', 'param', 'duration_ms', 'isi', 'onset_time', 'trigger_code']

    sequence = generate_random_sequence(N_TRIALS)

    print(f"开始杂乱序列，共 {N_TRIALS} trials")
    print(f"类型分布: tone={sum(1 for s in sequence if s['type']=='tone')} "
          f"chord={sum(1 for s in sequence if s['type']=='chord')} "
          f"noise={sum(1 for s in sequence if s['type']=='noise')}")
    print("-" * 40)

    clock = core.Clock()

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, trial in enumerate(sequence):
            stim_type   = trial['type']
            duration_ms = trial['duration_ms']
            isi         = round(random.uniform(*ISI_RANGE), 3)

            if stim_type == 'tone':
                stim         = make_pure_tone(trial['freq'], duration_ms)
                trigger_code = TRIGGER_TONE
            elif stim_type == 'chord':
                stim         = make_chord(trial['freq'], duration_ms)
                trigger_code = TRIGGER_CHORD
            else:
                stim         = make_white_noise(duration_ms)
                trigger_code = TRIGGER_NOISE

            onset_time = clock.getTime()

            stim.play()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            writer.writerow({
                'trial':        i + 1,
                'type':         stim_type,
                'param':        trial['param'],
                'duration_ms':  duration_ms,
                'isi':          isi,
                'onset_time':   f"{onset_time:.4f}",
                'trigger_code': trigger_code,
            })

            print(f"Trial {i+1:3d} | {stim_type:5s} | {trial['param']:25s} | "
                  f"{duration_ms}ms | ISI={isi*1000:.0f}ms | t={onset_time:.3f}s")

            # ESC 检测，同时等待音播完 + ISI
            if wait_with_escape(duration_ms / 1000 + isi - TRIGGER_DUR_MS / 1000):
                print("\n用户按下 ESC，返回主菜单")
                return

    print("-" * 40)
    print(f"实验结束，log 保存至 {log_file}")


if __name__ == "__main__":
    main()