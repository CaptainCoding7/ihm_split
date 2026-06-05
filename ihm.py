import tkinter as tk
import subprocess
import threading
import time

import win32gui
import win32con
import win32process


class EmbeddedApp:

    def __init__(self, container, exe_path):
        self.container = container
        self.exe_path = exe_path

        self.process = None
        self.hwnd = None

        self.container.bind("<Configure>", self.resize)

        threading.Thread(
            target=self.launch,
            daemon=True
        ).start()

    def launch(self):
        try:
            self.process = subprocess.Popen(self.exe_path)

            pid = self.process.pid

            hwnd = self.wait_for_main_window(pid)

            if hwnd:
                self.container.after(
                    0,
                    lambda: self.embed(hwnd)
                )

        except Exception as e:
            print(f"Erreur lancement {self.exe_path}: {e}")

    def wait_for_main_window(self, pid, timeout=30):

        start = time.time()

        while time.time() - start < timeout:

            hwnd = self.find_main_window(pid)

            if hwnd:
                return hwnd

            time.sleep(0.25)

        return None

    def find_main_window(self, pid):

        windows = []

        def callback(hwnd, _):

            if not win32gui.IsWindowVisible(hwnd):
                return

            if win32gui.GetParent(hwnd):
                return

            title = win32gui.GetWindowText(hwnd)

            if not title.strip():
                return

            _, window_pid = (
                win32process.GetWindowThreadProcessId(hwnd)
            )

            if window_pid == pid:
                windows.append(hwnd)

        win32gui.EnumWindows(callback, None)

        if not windows:
            return None

        windows.sort(
            key=lambda h: len(win32gui.GetWindowText(h)),
            reverse=True
        )

        return windows[0]

    def embed(self, hwnd):

        if not win32gui.IsWindow(hwnd):
            return

        self.hwnd = hwnd

        parent_hwnd = self.container.winfo_id()

        style = win32gui.GetWindowLong(
            hwnd,
            win32con.GWL_STYLE
        )

        style &= ~win32con.WS_POPUP
        style &= ~win32con.WS_CAPTION
        style &= ~win32con.WS_THICKFRAME
        style &= ~win32con.WS_MINIMIZEBOX
        style &= ~win32con.WS_MAXIMIZEBOX
        style &= ~win32con.WS_SYSMENU

        style |= win32con.WS_CHILD

        win32gui.SetWindowLong(
            hwnd,
            win32con.GWL_STYLE,
            style
        )

        win32gui.SetParent(
            hwnd,
            parent_hwnd
        )

        win32gui.SetWindowPos(
            hwnd,
            None,
            0,
            0,
            0,
            0,
            win32con.SWP_NOMOVE
            | win32con.SWP_NOSIZE
            | win32con.SWP_NOZORDER
            | win32con.SWP_FRAMECHANGED
        )

        win32gui.ShowWindow(
            hwnd,
            win32con.SW_SHOW
        )

        self.resize()

    def resize(self, event=None):

        if not self.hwnd:
            return

        if not win32gui.IsWindow(self.hwnd):
            return

        width = self.container.winfo_width()
        height = self.container.winfo_height()

        if width < 2 or height < 2:
            return

        try:
            win32gui.MoveWindow(
                self.hwnd,
                0,
                0,
                width,
                height,
                True
            )
        except Exception:
            pass

    def terminate(self):

        try:
            if self.process and self.process.poll() is None:
                self.process.terminate()
        except Exception:
            pass


def build_dashboard():

    root = tk.Tk()
    root.title("Dashboard Multi Applications")

    # Taille automatique de l'écran
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()

    root.geometry(
        f"{screen_width}x{screen_height}+0+0"
    )

    # Maximisé Windows
    try:
        root.state("zoomed")
    except Exception:
        pass

    # Grille 2 x 2
    for row in range(2):
        root.grid_rowconfigure(
            row,
            weight=1
        )

    for col in range(2):
        root.grid_columnconfigure(
            col,
            weight=1
        )

    frames = []

    for row in range(2):
        for col in range(2):

            frame = tk.Frame(
                root,
                bg="black",
                bd=1,
                relief="solid"
            )

            frame.grid(
                row=row,
                column=col,
                sticky="nsew",
                padx=2,
                pady=2
            )

            frames.append(frame)

    executables = [
        "C:\\Program Files (x86)\\VB\\Voicemeeter\\voicemeeter.exe",
        "C:\\Program Files (x86)\\AnyDesk\\AnyDesk.exe",
        "C:\\Program Files\\PuTTY\\putty.exe",
        "C:\\Program Files\\PuTTY\\putty.exe",
    ]

    apps = []

    for frame, exe in zip(frames, executables):

        apps.append(
            EmbeddedApp(
                frame,
                exe
            )
        )

    def on_close():

        for app in apps:
            app.terminate()

        root.destroy()

    root.protocol(
        "WM_DELETE_WINDOW",
        on_close
    )

    root.mainloop()


if __name__ == "__main__":
    build_dashboard()