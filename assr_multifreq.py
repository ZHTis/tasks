import numpy as np
import csv
import os
import sys
from datetime import datetime
from scipy.io import wavfile
from psychopy import sound, core
from triggerboxHandler import TriggerBoxHandler, wait_with_escape

# ── 参数配置 ──────────────────────────────────────────────

SAMPLE_RATE   = 44100

CARRIER_1     = 500
MOD_FREQ_1    = 40
MOD_DEPTH_1   = 1.0

CARRIER_2     = 2000
MOD_FREQ_2    = 80
MOD_DEPTH_2   = 1.0

BLOCK_DURATION = 60
N_BLOCKS       = 6
IBI            = 5

TRIGGER_DUR_MS      = 10
TRIGGER_BLOCK_START = 1
TRIGGER_BLOCK_END   = 2

# ── 路径 ──────────────────────────────────────────────────

def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

BASE_DIR = get_base_dir()
LOG_DIR  = os.path.join(BASE_DIR, "logs")
WAV_FILE = os.path.join(BASE_DIR, "ASSR_multifreq.wav")

# ── 生成刺激 ──────────────────────────────────────────────

def make_assr_stimulus(duration_s, sample_rate=SAMPLE_RATE):
    t     = np.linspace(0, duration_s, int(sample_rate * duration_s), endpoint=False)
    ch1   = np.sin(2 * np.pi * CARRIER_1 * t) * (1 + MOD_DEPTH_1 * np.sin(2 * np.pi * MOD_FREQ_1 * t))
    ch2   = np.sin(2 * np.pi * CARRIER_2 * t) * (1 + MOD_DEPTH_2 * np.sin(2 * np.pi * MOD_FREQ_2 * t))
    mixed = ch1 + ch2
    mixed = mixed / np.max(np.abs(mixed)) * 0.8
    return mixed

def generate_wav():
    """生成并保存 WAV，只在需要时调用"""
    os.makedirs(BASE_DIR, exist_ok=True)
    wave     = make_assr_stimulus(BLOCK_DURATION)
    wav_data = (wave * 32767).astype(np.int16)
    wavfile.write(WAV_FILE, SAMPLE_RATE, wav_data)
    print(f"WAV 已保存: {WAV_FILE}")

# ── 主函数 ────────────────────────────────────────────────

def main():
    # 生成 WAV（放在 main 里，不会在 import 时执行）
    print("生成 ASSR 刺激...")
    generate_wav()
    print(f"载波1: {CARRIER_1}Hz × {MOD_FREQ_1}Hz AM")
    print(f"载波2: {CARRIER_2}Hz × {MOD_FREQ_2}Hz AM")

    handler = TriggerBoxHandler(device="Dev1", line="port0/line0")

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file   = os.path.join(LOG_DIR, f"ASSR_multifreq_log_{timestamp}.csv")
    fieldnames = ['block', 'block_onset', 'block_offset', 'duration_s',
                  'carrier_1', 'mod_freq_1', 'carrier_2', 'mod_freq_2',
                  'trigger_start', 'trigger_end']

    print(f"\n开始 IHS Multi-Frequency ASSR")
    print(f"共 {N_BLOCKS} blocks，每块 {BLOCK_DURATION}s，IBI {IBI}s")
    print(f"总时长约 {(BLOCK_DURATION * N_BLOCKS + IBI * (N_BLOCKS-1)) / 60:.1f} 分钟")
    print("-" * 40)

    clock = core.Clock()
    stim  = sound.Sound(WAV_FILE)

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for b in range(N_BLOCKS):
            print(f"\nBlock {b+1}/{N_BLOCKS} 开始...")

            block_onset = clock.getTime()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            # 播放 + 进度条 + ESC
            stim.play()
            if wait_with_escape(BLOCK_DURATION,
                                on_escape=lambda: stim.stop(),
                                show_progress=True,
                                label=f"Block {b+1}/{N_BLOCKS}"):
                print("\n用户按下 ESC，返回主菜单")
                return
            stim.stop()

            block_offset = clock.getTime()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            writer.writerow({
                'block':         b + 1,
                'block_onset':   f"{block_onset:.4f}",
                'block_offset':  f"{block_offset:.4f}",
                'duration_s':    BLOCK_DURATION,
                'carrier_1':     CARRIER_1,
                'mod_freq_1':    MOD_FREQ_1,
                'carrier_2':     CARRIER_2,
                'mod_freq_2':    MOD_FREQ_2,
                'trigger_start': TRIGGER_BLOCK_START,
                'trigger_end':   TRIGGER_BLOCK_END,
            })

            print(f"Block {b+1} 结束 | "
                  f"onset={block_onset:.3f}s offset={block_offset:.3f}s | "
                  f"实际时长={block_offset-block_onset:.2f}s")

            if b < N_BLOCKS - 1:
                print(f"休息 {IBI}s...")
                if wait_with_escape(IBI,
                                    show_progress=True,
                                    label="休息"):
                    print("\n用户按下 ESC，返回主菜单")
                    return

    print("\n" + "-" * 40)
    print(f"ASSR 任务结束，log 保存至 {log_file}")


if __name__ == "__main__":
    main()