import sys
import os

base_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, base_dir)

import oddball_bird
import oddball_classic
import oddball_mix_chord
import oddball_mix_noise
import oddball_rand_seq
import assr_click_train
import assr_multifreq
import envelope_discrimination

TASKS = {
    "1": ("经典 Oddball（频率偏差）",      oddball_classic),
    "2": ("混音 Oddball（节律偏差/和弦）", oddball_mix_chord),
    "3": ("音色 Oddball（纯音 vs 噪声）",  oddball_mix_noise),
    "4": ("随机序列（纯音/和弦/噪声）",    oddball_rand_seq),
    "5": ("鸟叫 Oddball（5种鸟）",         oddball_bird),
    "6": ("ASSR Click Train（40/80Hz）",   assr_click_train),
    "7": ("IHS Multi-Frequency ASSR",      assr_multifreq),
    "8": ("包络辨别（8种条件）",            envelope_discrimination),
}

def show_menu():
    print("\n" + "=" * 45)
    print("   Auditory Stimuli Task Library")
    print("=" * 45)
    for key, (name, _) in TASKS.items():
        print(f"  [{key}] {name}")
    print("  [0] 退出")
    print("=" * 45)

def main():
    while True:
        show_menu()
        choice = input("\n请选择任务编号: ").strip()

        if choice == "0":
            print("退出")
            break
        elif choice in TASKS:
            name, module = TASKS[choice]
            print(f"\n启动: {name}\n")
            try:
                module.main()  # 直接调用，不用路径
            except KeyboardInterrupt:
                print("\n任务被中断")
            except Exception as e:
                print(f"\n任务出错: {e}")
                import traceback
                traceback.print_exc()
            input("\n按 Enter 返回菜单...")
        else:
            print("无效输入")

if __name__ == "__main__":
    main()