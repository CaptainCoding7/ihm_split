import tkinter as tk
import subprocess
import threading
import time

import win32gui
import win32con
import win32process


class EmbeddedApp:

    VIRTUAL_WIDTH = 2000
    VIRTUAL_HEIGHT = 1500

    def __init__(self, parent, exe_path):

        self.exe_path = exe_path

        self.process = None
        self.hwnd = None

        self.offset_x = 0
        self.offset_y = 0

        # -----------------------------
        # Structure :
        #
        # parent
        #   ├─ viewport
        #   ├─ scrollbar verticale
        #   └─ scrollbar horizontale
        # -----------------------------

        self.viewport = tk.Frame(
            parent,
            bg="black"
        )

        self.viewport.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.v_scroll = tk.Scrollbar(
            parent,
            orient="vertical",
            command=self.on_vertical_scroll
        )

        self.v_scroll.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        self.h_scroll = tk.Scrollbar(
            parent,
            orient="horizontal",
            command=self.on_horizontal_scroll
        )

        self.h_scroll.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        parent.grid_rowconfigure(
            0,
            weight=1
        )

        parent.grid_columnconfigure(
            0,
            weight=1
        )

        self.v_scroll.set(0.0, 0.25)
        self.h_scroll.set(0.0, 0.25)

        self.viewport.bind(
            "<Configure>",
            self.resize
        )

        threading.Thread(
            target=self.launch,
            daemon=True
        ).start()

    # --------------------------------------------------

    def launch(self):

        try:

            self.process = subprocess.Popen(
                self.exe_path
            )

            pid = self.process.pid

            hwnd = self.wait_for_main_window(
                pid
            )

            if hwnd:

                self.viewport.after(
                    0,
                    lambda: self.embed(hwnd)
                )

        except Exception as e:

            print(
                f"Erreur lancement {self.exe_path} : {e}"
            )

    # --------------------------------------------------

    def wait_for_main_window(
        self,
        pid,
        timeout=30
    ):

        start = time.time()

        while time.time() - start < timeout:

            hwnd = self.find_main_window(pid)

            if hwnd:
                return hwnd

            time.sleep(0.25)

        return None

    # --------------------------------------------------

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
                win32process
                .GetWindowThreadProcessId(hwnd)
            )

            if window_pid == pid:
                windows.append(hwnd)

        win32gui.EnumWindows(
            callback,
            None
        )

        if not windows:
            return None

        return windows[0]

    # --------------------------------------------------

    def embed(self, hwnd):

        self.hwnd = hwnd

        parent_hwnd = self.viewport.winfo_id()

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

    # --------------------------------------------------

    def on_horizontal_scroll(
        self,
        action,
        value,
        unit=None
    ):

        if action == "moveto":

            self.offset_x = int(
                float(value)
                * self.VIRTUAL_WIDTH
            )

        elif action == "scroll":

            self.offset_x += (
                int(value) * 50
            )

        self.offset_x = max(
            0,
            min(
                self.offset_x,
                self.VIRTUAL_WIDTH
            )
        )

        self.resize()

    # --------------------------------------------------

    def on_vertical_scroll(
        self,
        action,
        value,
        unit=None
    ):

        if action == "moveto":

            self.offset_y = int(
                float(value)
                * self.VIRTUAL_HEIGHT
            )

        elif action == "scroll":

            self.offset_y += (
                int(value) * 50
            )

        self.offset_y = max(
            0,
            min(
                self.offset_y,
                self.VIRTUAL_HEIGHT
            )
        )

        self.resize()

    # --------------------------------------------------

    def resize(self, event=None):

        if not self.hwnd:
            return

        if not win32gui.IsWindow(self.hwnd):
            return

        try:

            win32gui.MoveWindow(
                self.hwnd,
                -self.offset_x,
                -self.offset_y,
                self.VIRTUAL_WIDTH,
                self.VIRTUAL_HEIGHT,
                True
            )

        except Exception:
            pass

    # --------------------------------------------------

    def terminate(self):

        try:

            if (
                self.process
                and self.process.poll() is None
            ):
                self.process.terminate()

        except Exception:
            pass


# ======================================================
# Dashboard
# ======================================================

root = tk.Tk()

root.title(
    "Dashboard Multi Applications"
)

screen_width = (
    root.winfo_screenwidth()
)

screen_height = (
    root.winfo_screenheight()
)

root.geometry(
    f"{screen_width}x{screen_height}+0+0"
)

try:
    root.state("zoomed")
except Exception:
    pass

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
            bd=2,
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
    "C:\\Program Files\\PuTTY\\putty.exe"
]

apps = []

for frame, exe in zip(
    frames,
    executables
):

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