import nidaqmx
import time
from nidaqmx.system import System
from psychopy import core
from pynput import keyboard as kb

_escape_pressed = False

def _on_press(key):
    global _escape_pressed
    if key == kb.Key.esc:
        _escape_pressed = True

# 启动全局键盘监听
_listener = kb.Listener(on_press=_on_press)
_listener.start()

def wait_with_escape(duration, on_escape=None, show_progress=False, label=""):
    """
    等待指定时间，期间可按 ESC 中断
    show_progress: 是否显示进度条
    label: 进度条前缀标签
    """
    global _escape_pressed
    _escape_pressed = False
    clock = core.Clock()

    while clock.getTime() < duration:
        if _escape_pressed:
            if on_escape:
                on_escape()
            if show_progress:
                print()  # 换行
            return True

        if show_progress:
            elapsed  = clock.getTime()
            percent  = elapsed / duration
            bars     = int(percent * 30)
            bar      = "█" * bars + "░" * (30 - bars)
            remain   = duration - elapsed
            print(f"\r  {label} [{bar}] {percent*100:5.1f}%  剩余 {remain:.1f}s  (ESC退出)",
                  end="", flush=True)

        core.wait(0.01)

    if show_progress:
        print(f"\r  {label} [{'█' * 30}] 100.0%  完成{'':20}", flush=True)

    return False


class TriggerBoxHandler:
    """NI USB-6501 Trigger Box Handler"""

    def __init__(self, device="Dev1", line="port0/line0"):
        self.device = device
        self.line = line
        self.channel = f"{device}/{line}"
        self.available = self._check_device()

    # ── 设备信息 ──────────────────────────────────────────

    def _check_device(self):
        """检查设备是否可用"""
        try:
            system = System.local()
            device_names = [d.name for d in system.devices]
            if self.device in device_names:
                print(f"[TriggerBox] 设备 {self.device} 已连接")
                return True
            else:
                print(f"[TriggerBox] 未找到设备 {self.device}，进入模拟模式")
                return False
        except Exception as e:
            print(f"[TriggerBox] 设备检测失败：{e}，进入模拟模式")
            return False


    def print_system_info(self):
        """打印驱动版本和所有设备信息"""
        if not self.available:
            print("[TriggerBox] 模拟模式，无设备信息")
            return
        
        system = System.local()

        print(f"NI-DAQmx Driver Version: {system.driver_version}")
        print(f"\nDevices found: {len(system.devices)}")

        for device in system.devices:
            print(f"\n  Device: {device.name}")
            print(f"  Product: {device.product_type}")
            print(f"  Serial:  {device.dev_serial_num}")
            print(f"  AI channels: {[ch.name for ch in device.ai_physical_chans]}")
            print(f"  AO channels: {[ch.name for ch in device.ao_physical_chans]}")
            print(f"  DI lines:  ")
            for ch in device.di_lines:
                print(f"    {ch.name}")
            print(f"\n  DO lines:   \n")
            for ch in device.do_lines:
                print(f"    {ch.name}")
            

    # ── 打标 ──────────────────────────────────────────────

    def send_trigger(self, duration=0.001):
        """
        发送 TTL 脉冲

        参数:
            duration: 脉冲持续时间（秒），默认 1ms
        """

        if not self.available:
            print(f"[TriggerBox] 模拟发送: {self.channel}, duration={duration*1000:.1f}ms")
            return
        
        with nidaqmx.Task() as task:
            task.do_channels.add_do_chan(self.channel)
            task.write(True)
            print(f"Sending: {self.channel}, duration={duration*1000:.1f}ms")
            time.sleep(duration)
            task.write(False)
            print(f"Trigger sent: {self.channel}, duration={duration*1000:.1f}ms")
            

    def send_trigger_ms(self, duration_ms=1):
        """
        发送 TTL 脉冲（毫秒单位，更直观）

        参数:
            duration_ms: 脉冲持续时间（毫秒），默认 1ms
        """
        self.send_trigger(duration=duration_ms / 1000)
       


if __name__ == "__main__":
    handler = TriggerBoxHandler(device="Dev1", line="port0/line0")

    # 查看设备信息
    handler.print_system_info()

    # 发送 1ms 脉冲
    handler.send_trigger(duration=0.001)

    # 发送 10ms 脉冲（毫秒接口更直观）
    handler.send_trigger_ms(duration_ms=10)