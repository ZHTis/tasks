import numpy as np
import csv
import os
import random
from datetime import datetime
from psychopy import sound, core
from triggerboxHandler import TriggerBoxHandler,wait_with_escape

# ── 参数配置 ──────────────────────────────────────────────

SAMPLE_RATE   = 44100
N_TRIALS      = 150       # 总 trial 数
SOA           = 1.2       # s
ISI_RANGE     = (0.3, 0.6)
TRIGGER_DUR_MS = 10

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


# ── 鸟种定义 ──────────────────────────────────────────────
# 每种鸟用不同的声学参数模拟其叫声特征
# freq_start/end: 频率扫描范围（FM sweep 模拟音调变化）
# duration_ms: 单个音节时长
# n_syllables: 音节数
# syllable_gap_ms: 音节间隔
# trigger_code: 对应 TTL code

BIRD_SPECIES = {
    'warbler': {
        'freq_start':    3000,
        'freq_end':      6000,
        'duration_ms':   80,
        'n_syllables':   5,
        'syllable_gap_ms': 60,
        'trigger_code':  1,
        'desc':          '莺类：快速上扫FM，多音节',
    },
    'cuckoo': {
        'freq_start':    600,
        'freq_end':      500,
        'duration_ms':   300,
        'n_syllables':   2,
        'syllable_gap_ms': 400,
        'trigger_code':  2,
        'desc':          '布谷鸟：下扫FM，两音节，低频',
    },
    'sparrow': {
        'freq_start':    2000,
        'freq_end':      4000,
        'duration_ms':   50,
        'n_syllables':   8,
        'syllable_gap_ms': 30,
        'trigger_code':  3,
        'desc':          '麻雀：短促高频，密集音节',
    },
    'owl': {
        'freq_start':    400,
        'freq_end':      400,
        'duration_ms':   500,
        'n_syllables':   1,
        'syllable_gap_ms': 0,
        'trigger_code':  4,
        'desc':          '猫头鹰：低频纯音，单音节长音',
    },
    'swallow': {
        'freq_start':    4000,
        'freq_end':      2000,
        'duration_ms':   120,
        'n_syllables':   3,
        'syllable_gap_ms': 80,
        'trigger_code':  5,
        'desc':          '燕子：下扫FM，三音节',
    },
}

# ── 合成鸟叫 ──────────────────────────────────────────────

def make_syllable(freq_start, freq_end, duration_ms, sample_rate=SAMPLE_RATE):
    """生成单个音节：FM sweep + 梯形包络防止咔哒声"""
    duration = duration_ms / 1000
    n        = int(sample_rate * duration)
    t        = np.linspace(0, duration, n, endpoint=False)

    # FM sweep
    freq_t = np.linspace(freq_start, freq_end, n)
    phase  = 2 * np.pi * np.cumsum(freq_t) / sample_rate
    wave   = np.sin(phase)

    # 梯形包络：5ms 起音/收音
    ramp = int(sample_rate * 0.005)
    envelope = np.ones(n)
    envelope[:ramp]  = np.linspace(0, 1, ramp)
    envelope[-ramp:] = np.linspace(1, 0, ramp)
    wave = wave * envelope

    return wave

def make_bird_call(species_params, sample_rate=SAMPLE_RATE):
    """拼接多个音节生成完整鸟叫"""
    p            = species_params
    gap_samples  = int(sample_rate * p['syllable_gap_ms'] / 1000)
    gap          = np.zeros(gap_samples)
    syllable     = make_syllable(p['freq_start'], p['freq_end'],
                                 p['duration_ms'], sample_rate)

    parts = []
    for i in range(p['n_syllables']):
        parts.append(syllable.copy())
        if i < p['n_syllables'] - 1:
            parts.append(gap)

    wave = np.concatenate(parts)
    wave = wave / np.max(np.abs(wave)) * 0.8
    return sound.Sound(wave, sampleRate=sample_rate)

# ── 生成 trial 序列 ───────────────────────────────────────

def generate_sequence(species_list, n_trials):
    """每种鸟均匀分配，随机打乱"""
    repeats  = n_trials // len(species_list)
    sequence = species_list * repeats
    remainder = n_trials - len(sequence)
    sequence += random.sample(species_list, remainder)
    random.shuffle(sequence)
    return sequence

# ── main ────────────────────────────────────────────────

def main():
    handler = TriggerBoxHandler(device="Dev1", line="port0/line0")


    print("合成鸟叫中...")
    stimuli = {name: make_bird_call(params)
            for name, params in BIRD_SPECIES.items()}
    print("完成\n")

    for name, params in BIRD_SPECIES.items():
        print(f"  {name:10s} | {params['desc']}")

    os.makedirs(LOG_DIR, exist_ok=True)
    timestamp  = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file   = os.path.join(LOG_DIR, f"oddball_bird_{timestamp}.csv")
    fieldnames = ['trial', 'species', 'trigger_code', 'onset_time', 'isi']

    species_list = list(BIRD_SPECIES.keys())
    sequence     = generate_sequence(species_list, N_TRIALS)

    counts = {s: sequence.count(s) for s in species_list}
    print(f"\n共 {N_TRIALS} trials，分布: {counts}")
    print("-" * 40)


    clock = core.Clock()

    with open(log_file, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for i, species in enumerate(sequence):
            params       = BIRD_SPECIES[species]
            trigger_code = params['trigger_code']
            isi          = round(random.uniform(*ISI_RANGE), 3)
            onset_time   = clock.getTime()

            stimuli[species].play()
            handler.send_trigger_ms(duration_ms=TRIGGER_DUR_MS)

            writer.writerow({
                'trial':        i + 1,
                'species':      species,
                'trigger_code': trigger_code,
                'onset_time':   f"{onset_time:.4f}",
                'isi':          isi,
            })

            print(f"Trial {i+1:3d} | {species:10s} | code={trigger_code} | t={onset_time:.3f}s")

            # 等音播完 + ISI
            total_dur = (params['duration_ms'] * params['n_syllables'] +
                        params['syllable_gap_ms'] * (params['n_syllables'] - 1)) / 1000
            
            # ESC 检测
            if wait_with_escape(SOA - TRIGGER_DUR_MS / 1000):
                print("\n用户按下 ESC，返回主菜单")
                return
            
    

    print("-" * 40)
    print(f"实验结束，log 保存至 {log_file}")

if __name__ == "__main__":
    main()

    