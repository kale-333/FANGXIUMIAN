"""
减减防休眠 V1.0
每隔指定时间自动轻微移动鼠标，防止云服务器/远程桌面检测无动作。
支持：启动/停止、间隔设置、全局热键F6切换、最小化到托盘。
"""

import tkinter as tk
from tkinter import ttk
import threading
import time
import random
import ctypes
import ctypes.wintypes
import sys
import os

# ── Windows API ──
user32 = ctypes.windll.user32

def get_cursor_pos():
    pt = ctypes.wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y

def set_cursor_pos(x, y):
    user32.SetCursorPos(int(x), int(y))

def mouse_event(dx, dy):
    """用相对移动方式移动鼠标（更隐蔽）。"""
    user32.mouse_event(0x0001, dx, dy, 0, 0)


# ── 全局热键注册 ──
MOD_NONE = 0x0000
VK_F6 = 0x75
WM_HOTKEY = 0x0312
HOTKEY_ID = 1

def register_hotkey(hwnd, key_id, vk):
    return user32.RegisterHotKey(hwnd, key_id, MOD_NONE, vk)

def unregister_hotkey(hwnd, key_id):
    user32.UnregisterHotKey(hwnd, key_id)


# ── 鼠标防休眠引擎 ──
class MouseMover:
    def __init__(self):
        self.running = False
        self.interval = 60  # 秒
        self.offset = 2     # 像素
        self._thread = None
        self._stop_event = threading.Event()
        self.move_count = 0

    def start(self):
        if self.running:
            return
        self.running = True
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False
        self._stop_event.set()

    def toggle(self):
        if self.running:
            self.stop()
        else:
            self.start()

    def _loop(self):
        while not self._stop_event.is_set():
            self._move_mouse()
            self.move_count += 1
            # 等待interval秒，但每0.5秒检查一次是否需要停止
            for _ in range(int(self.interval * 2)):
                if self._stop_event.is_set():
                    return
                time.sleep(0.5)

    def _move_mouse(self):
        """轻微移动鼠标然后移回，防检测更自然。"""
        try:
            x, y = get_cursor_pos()
            dx = random.choice([-self.offset, self.offset])
            dy = random.choice([-self.offset, self.offset])
            # 先移开
            mouse_event(dx, dy)
            time.sleep(0.05 + random.random() * 0.05)
            # 再移回（更自然，不干扰用户操作）
            mouse_event(-dx, -dy)
        except Exception:
            pass


# ── GUI ──
class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("减减防休眠 V1.0")
        self.root.geometry("360x240")
        self.root.resizable(False, False)

        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon.ico')
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass

        self.mover = MouseMover()
        self._build_ui()
        self._register_hotkey()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill='both', expand=True)

        # ── 按钮区（置顶）──
        btn_frame = ttk.Frame(main)
        btn_frame.pack(fill='x', pady=(0, 8))

        self.toggle_btn = ttk.Button(btn_frame, text="[ 开始防休眠 ]", command=self.toggle)
        self.toggle_btn.pack(side='left', padx=4, ipadx=10, ipady=4)

        ttk.Button(btn_frame, text="[ 退出 ]", command=self._on_close).pack(side='left', padx=4, ipadx=6)

        # ── 状态 ──
        self.status_var = tk.StringVar(value='● 已停止')
        self.status_label = ttk.Label(btn_frame, textvariable=self.status_var, foreground='red', font=('微软雅黑', 10, 'bold'))
        self.status_label.pack(side='left', padx=12)

        # ── 设置区 ──
        settings = ttk.LabelFrame(main, text="设置", padding=8)
        settings.pack(fill='x', pady=(0, 8))

        row1 = ttk.Frame(settings)
        row1.pack(fill='x', pady=2)
        ttk.Label(row1, text="移动间隔（秒）：").pack(side='left')
        self.interval_var = tk.StringVar(value='60')
        ttk.Entry(row1, textvariable=self.interval_var, width=8).pack(side='left', padx=4)
        ttk.Label(row1, text="（建议30~300秒）", foreground='#999').pack(side='left', padx=4)

        row2 = ttk.Frame(settings)
        row2.pack(fill='x', pady=2)
        ttk.Label(row2, text="移动幅度（像素）：").pack(side='left')
        self.offset_var = tk.StringVar(value='2')
        ttk.Entry(row2, textvariable=self.offset_var, width=8).pack(side='left', padx=4)
        ttk.Label(row2, text="（1~10像素，越小越隐蔽）", foreground='#999').pack(side='left', padx=4)

        ttk.Button(settings, text="应用设置", command=self.apply_settings).pack(anchor='w', pady=(4, 0))

        # ── 信息区 ──
        info = ttk.Frame(main)
        info.pack(fill='x')

        self.count_var = tk.StringVar(value='已移动: 0 次')
        ttk.Label(info, textvariable=self.count_var, foreground='#666').pack(side='left')

        ttk.Label(info, text="热键 F6 切换 开/停", foreground='#999').pack(side='right')

        # 定时更新计数
        self._update_count()

    def _register_hotkey(self):
        """注册F6全局热键。"""
        self.root.after(100, self._try_register_hotkey)

    def _try_register_hotkey(self):
        try:
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            if register_hotkey(hwnd, HOTKEY_ID, VK_F6):
                self.root.bind('<WM_HOTKEY>', self._on_hotkey)
                # 用after轮询消息
                self._poll_hotkey()
        except Exception:
            pass

    def _poll_hotkey(self):
        """轮询Windows消息队列中的热键消息。"""
        msg = ctypes.wintypes.MSG()
        while user32.PeekMessageW(ctypes.byref(msg), 0, WM_HOTKEY, WM_HOTKEY, 1):
            self.toggle()
        self.root.after(200, self._poll_hotkey)

    def _on_hotkey(self, event=None):
        self.toggle()

    def toggle(self):
        self.mover.toggle()
        if self.mover.running:
            self.status_var.set('● 运行中')
            self.status_label.configure(foreground='green')
            self.toggle_btn.configure(text="[ 停止防休眠 ]")
        else:
            self.status_var.set('● 已停止')
            self.status_label.configure(foreground='red')
            self.toggle_btn.configure(text="[ 开始防休眠 ]")

    def apply_settings(self):
        try:
            interval = int(self.interval_var.get())
            if interval < 5:
                interval = 5
            self.mover.interval = interval
            self.interval_var.set(str(interval))

            offset = int(self.offset_var.get())
            if offset < 1:
                offset = 1
            if offset > 10:
                offset = 10
            self.mover.offset = offset
            self.offset_var.set(str(offset))
        except ValueError:
            pass

    def _update_count(self):
        self.count_var.set(f'已移动: {self.mover.move_count} 次')
        self.root.after(1000, self._update_count)

    def _on_close(self):
        self.mover.stop()
        try:
            unregister_hotkey(0, HOTKEY_ID)
        except Exception:
            pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == '__main__':
    app = App()
    app.run()
