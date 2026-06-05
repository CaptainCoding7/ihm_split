import tkinter as tk
import subprocess
import time

import win32gui
import win32con
import win32process
import win32api


class EmbeddedApp:
    def __init__(self, parent_frame, exe_path):
        self.parent_frame = parent_frame
        self.exe_path = exe_path

        self.process = None
        self.embedded_hwnd = None

        self.launch_and_embed()

        self.parent_frame.bind("<Configure>", self.on_resize)

    def launch_and_embed(self):
        # Lancement de l'application externe
        self.process = subprocess.Popen(self.exe_path)

        pid = self.process.pid

        # Attente de la création de la fenêtre
        timeout = 20
        start = time.time()

        while time.time() - start < timeout:
            hwnd = self.find_main_window(pid)

            if hwnd:
                self.embed_window(hwnd)
                return

            time.sleep(0.2)

        raise RuntimeError("Fenêtre de l'application introuvable")

    def find_main_window(self, pid):
        result = []

        def callback(hwnd, extra):
            if not win32gui.IsWindowVisible(hwnd):
                return

            _, window_pid = win32process.GetWindowThreadProcessId(hwnd)

            if window_pid == pid:
                result.append(hwnd)

        win32gui.EnumWindows(callback, None)

        return result[0] if result else None

    def embed_window(self, hwnd):
        self.embedded_hwnd = hwnd

        container_hwnd = self.parent_frame.winfo_id()

        # Retire les bordures de la fenêtre externe
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)

        style &= ~(
            win32con.WS_CAPTION
            | win32con.WS_THICKFRAME
            | win32con.WS_MINIMIZEBOX
            | win32con.WS_MAXIMIZEBOX
            | win32con.WS_SYSMENU
        )

        style |= win32con.WS_CHILD

        win32gui.SetWindowLong(hwnd, win32con.GWL_STYLE, style)

        # Réaffecte la fenêtre au Frame Tkinter
        win32gui.SetParent(hwnd, container_hwnd)

        self.on_resize()

        win32gui.ShowWindow(hwnd, win32con.SW_SHOW)

    def on_resize(self, event=None):
        if not self.embedded_hwnd:
            return

        width = self.parent_frame.winfo_width()
        height = self.parent_frame.winfo_height()

        win32gui.MoveWindow(
            self.embedded_hwnd,
            0,
            0,
            width,
            height,
            True
        )


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Hôte Tkinter")

    root.geometry("1200x900")

    frame = tk.Frame(root, bg="black")
    frame.pack(fill="both", expand=True)

    # Exemple : Notepad
    EmbeddedApp(frame, r"C:\\Program Files (x86)\\VB\\Voicemeeter\\voicemeeter.exe")

    root.mainloop()