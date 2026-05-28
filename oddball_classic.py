import random
import csv
from datetime import datetime
from psychopy import sound, core
from triggerboxHandler import TriggerBoxHandler, wait_with_escape
# ── 参数配置 ──────────────────────────────────────────────

STANDARD_FREQ   = 1000   # 标准音频率 Hz
DEVIANT_FREQ    = 1500   # 偏差音频率 Hz
TONE_DURATION   = 0.05   # 音调时长 s
SOA             = 0.6    # 刺激onset异步 s（两个音之间的间隔）
DEVIANT_RATIO   = 0.2    # 偏差音比例
N_TRIALS        = 200    # 总trial数
TRIGGER_DUR_MS  = 10     # TTL脉冲时长 ms

TRIGGER_STANDARD = 1     # 标准音 trigger code（未来可扩展）
TRIGGER_DEVIANT  = 2     # 偏差音 trigger code

import os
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

# ── 初始化 ────────────────────────────────────────────────

standard_sound = sound.Sound(STANDARD_FREQ, secs=TONE_DURATION)
deviant_sound  = sound.Sound(DEVIANT_FREQ,  secs=TONE_DURATION)

# ── 生成trial序列 ─────────────────────────────────────────

def generate_sequence(n_trials, deviant_ratio, min_standard=3):
    """
    生成oddball序列
    保证偏差音之间至少有 min_standard 个标准音
    """
    sequence = []
    i = 0
    while i < n_trials:
        # 保证开头和偏差音后有足够标准音
        if len(sequence) < min_standard or sequence[-1] == 'deviant':
            sequence.append('standard')
        elif random.random() < deviant_ratio:
            sequence.append('deviant')
        else:
            sequence.append('standard')
        i += 1
    return sequence[:n_trials]

# ── log 初始化 ────────────────────────────────────────────

timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file   = f"oddball_oddball_classic_{timestamp}.csv"
fieldnames = ['trial', 'type', 'freq', 'onset_time', 'trigger_code']

# ── 主程序 ────────────────────────────────────────────────
def main():
    handler = TriggerBoxHandler(device="Dev1", line="port0/line0")
    sequence = generate_sequence(N_TRIALS, DEVIANT_RATIO)

    print(f"开始 oddball 范式，共 {N_TRIALS} trials")
    print(f"标准音: {STANDARD_FREQ}Hz  偏差音: {DEVIANT_FREQ}Hz")
    print(f"偏差音数量: {sequence.count('deviant')} / {N_TRIALS}")
    print("-" * 40)

    clock = core.Clock()

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, trial_type in enumerate(sequence):
            if trial_type == 'standard':
                stim         = standard_sound
                freq         = STANDARD_FREQ
                trigger_code = TRIGGER_STANDARD
            else:
                stim         = deviant_sound
                freq         = DEVIANT_FREQ
                trigger_code = TRIGGER_DEVIANT

            onset_time = clock.getTime()

            # 播放 + 同步发送 trigger
            stim.play()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            # 记录 log
            writer.writerow({
                'trial':        i + 1,
                'type':         trial_type,
                'freq':         freq,
                'onset_time':   f"{onset_time:.4f}",
                'trigger_code': trigger_code
            })

            print(f"Trial {i+1:3d} | {trial_type:8s} | {freq}Hz | t={onset_time:.3f}s")
            
            # ESC 检测
            if wait_with_escape(SOA - TRIGGER_DUR_MS / 1000):
                print("\n用户按下 ESC，返回主菜单")
                return

    

    print("-" * 40)
    print(f"实验结束，log 保存至 {log_file}")



if __name__ == "__main__":
    main()