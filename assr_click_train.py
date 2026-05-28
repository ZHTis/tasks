import numpy as np
import csv
import os
from datetime import datetime
from psychopy import sound, core
from dist.oddball_bird import SOA
from triggerboxHandler import TriggerBoxHandler,wait_with_escape

# ── 参数配置 ──────────────────────────────────────────────

SAMPLE_RATE     = 44100
CARRIER_FREQ    = 1000   # 载波频率 Hz
CLICK_DUR_MS    = 1      # 单个 click 时长 ms（越短越接近理想脉冲）

# Block 设计
BLOCK_DURATION  = 60     # 每个 block 时长 s
N_BLOCKS        = 6      # 总 block 数（40Hz x3, 80Hz x3 交替）
IBI             = 5      # block 间间隔 s（inter-block interval）

# 调制频率
MOD_FREQS       = [40, 80]   # Hz，交替呈现

TRIGGER_DUR_MS  = 10
TRIGGER_BLOCK_START_40 = 1
TRIGGER_BLOCK_START_80 = 2
TRIGGER_BLOCK_END      = 9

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

# ── 生成 click train ──────────────────────────────────────

def make_click_train(mod_freq, duration_s, sample_rate=SAMPLE_RATE, click_dur_ms=CLICK_DUR_MS):
    """
    生成 click train
    每隔 1/mod_freq 秒放一个短脉冲
    """
    n_samples    = int(sample_rate * duration_s)
    wave         = np.zeros(n_samples)
    click_samples = int(sample_rate * click_dur_ms / 1000)
    interval     = int(sample_rate / mod_freq)

    for onset in range(0, n_samples, interval):
        end = min(onset + click_samples, n_samples)
        wave[onset:end] = 1.0

    # 用载波调制（可选，保留音色）
    t         = np.linspace(0, duration_s, n_samples, endpoint=False)
    carrier   = np.sin(2 * np.pi * CARRIER_FREQ * t)
    wave      = wave * carrier
    wave      = wave / np.max(np.abs(wave)) * 0.8

    return sound.Sound(wave, sampleRate=sample_rate)

# ── 初始化 ────────────────────────────────────────────────
def main():
    handler = TriggerBoxHandler(device="Dev1", line="port0/line0")

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file   = os.path.join(LOG_DIR, f"ASSR_click_train_{timestamp}.csv")
    fieldnames = ['block', 'mod_freq', 'block_onset', 'block_offset', 'trigger_code']

    # 预生成两种 click train
    print("生成 click train 中...")
    stimuli = {
        40: make_click_train(40, BLOCK_DURATION),
        80: make_click_train(80, BLOCK_DURATION),
    }
    print("完成")

    # block 顺序：40 80 40 80 40 80
    block_sequence = [MOD_FREQS[i % 2] for i in range(N_BLOCKS)]

    print(f"\n开始 ASSR 任务")
    print(f"调制方式: click train  载波: {CARRIER_FREQ}Hz")
    print(f"Block 时长: {BLOCK_DURATION}s  共 {N_BLOCKS} blocks  IBI: {IBI}s")
    print(f"Block 顺序: {block_sequence}")
    print("-" * 40)

    # ── 主程序 ────────────────────────────────────────────────

    clock = core.Clock()

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for b, mod_freq in enumerate(block_sequence):
            trigger_code = TRIGGER_BLOCK_START_40 if mod_freq == 40 else TRIGGER_BLOCK_START_80

            print(f"\nBlock {b+1}/{N_BLOCKS} | {mod_freq}Hz click train | 开始...")

            block_onset = clock.getTime()

            # block 开始 trigger
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            # 播放
            stimuli[mod_freq].play()
            if wait_with_escape(BLOCK_DURATION, on_escape=lambda: stimuli[mod_freq].stop(), 
                                show_progress=True, 
                                label=f"Block {b+1}/{N_BLOCKS} {mod_freq}Hz)"):
                print("\n用户按下 ESC，返回主菜单")
                return
            stimuli[mod_freq].stop()

            block_offset = clock.getTime()

            # block 结束 trigger
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            writer.writerow({
                'block':        b + 1,
                'mod_freq':     mod_freq,
                'block_onset':  f"{block_onset:.4f}",
                'block_offset': f"{block_offset:.4f}",
                'trigger_code': trigger_code,
            })

            print(f"Block {b+1} 结束 | onset={block_onset:.3f}s offset={block_offset:.3f}s")
            
            # IBI（最后一个 block 后不等待）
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