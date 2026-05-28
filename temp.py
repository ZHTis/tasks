from triggerboxHandler import TriggerBoxHandler
from pynput import keyboard

handler = TriggerBoxHandler(device="Dev1", line="port0/line0")

def on_press(key):
    try:
        if key.char == 'l':
            handler.send_trigger_ms(duration_ms=1500)
    except AttributeError:
        pass  # 特殊键忽略

print("按 L 键发送 500ms trigger，按 Esc 退出")

with keyboard.Listener(on_press=on_press) as listener:
    listener.join()