import tkinter as tk
import subprocess
import threading
import time

import win32gui
import win32con
import win32process


class EmbeddedApp:

    DEFAULT_VIRTUAL_WIDTH = 2000
    DEFAULT_VIRTUAL_HEIGHT = 1500

    def __init__(self, parent, exe_path):

        self.exe_path = exe_path

        self.process = None
        self.hwnd = None

        self.offset_x = 0
        self.offset_y = 0

        self.native_width = None
        self.native_height = None

        self.virtual_width = self.DEFAULT_VIRTUAL_WIDTH
        self.virtual_height = self.DEFAULT_VIRTUAL_HEIGHT

        # -------------------------
        # Layout interne
        # -------------------------

        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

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

        self.viewport.bind(
            "<Configure>",
            self.resize
        )

        threading.Thread(
            target=self.launch,
            daemon=True
        ).start()

    # ----------------------------------------------------

    def launch(self):

        try:

            self.process = subprocess.Popen(
                self.exe_path
            )

            pid = self.process.pid

            hwnd = self.wait_for_main_window(pid)

            if hwnd:

                self.viewport.after(
                    0,
                    lambda: self.embed(hwnd)
                )

        except Exception as e:

            print(
                f"Erreur lancement {self.exe_path}: {e}"
            )

    # ----------------------------------------------------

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

    # ----------------------------------------------------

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

    # ----------------------------------------------------

    def embed(self, hwnd):

        self.hwnd = hwnd

        try:
            left, top, right, bottom = (
                win32gui.GetWindowRect(hwnd)
            )

            self.native_width = right - left
            self.native_height = bottom - top

            self.virtual_width = self.native_width
            self.virtual_height = self.native_height

        except Exception:
            pass

        parent_hwnd = (
            self.viewport.winfo_id()
        )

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

        self.update_scrollbars()

        self.resize()

    # ----------------------------------------------------

    def update_scrollbars(self):

        viewport_w = max(
            self.viewport.winfo_width(),
            1
        )

        viewport_h = max(
            self.viewport.winfo_height(),
            1
        )

        app_w = self.virtual_width
        app_h = self.virtual_height

        if viewport_w >= app_w:
            self.h_scroll.grid_remove()
        else:
            self.h_scroll.grid(
                row=1,
                column=0,
                sticky="ew"
            )

        if viewport_h >= app_h:
            self.v_scroll.grid_remove()
        else:
            self.v_scroll.grid(
                row=0,
                column=1,
                sticky="ns"
            )

        h_ratio = min(
            viewport_w / app_w,
            1.0
        )

        v_ratio = min(
            viewport_h / app_h,
            1.0
        )

        start_x = self.offset_x / max(app_w, 1)
        start_y = self.offset_y / max(app_h, 1)

        self.h_scroll.set(
            start_x,
            min(start_x + h_ratio, 1.0)
        )

        self.v_scroll.set(
            start_y,
            min(start_y + v_ratio, 1.0)
        )

    # ----------------------------------------------------

    def on_horizontal_scroll(
        self,
        action,
        value,
        unit=None
    ):

        if action == "moveto":

            max_x = max(
                self.virtual_width
                - self.viewport.winfo_width(),
                0
            )

            self.offset_x = int(
                float(value) * max_x
            )

        elif action == "scroll":

            self.offset_x += (
                int(value) * 50
            )

        self.resize()

    # ----------------------------------------------------

    def on_vertical_scroll(
        self,
        action,
        value,
        unit=None
    ):

        if action == "moveto":

            max_y = max(
                self.virtual_height
                - self.viewport.winfo_height(),
                0
            )

            self.offset_y = int(
                float(value) * max_y
            )

        elif action == "scroll":

            self.offset_y += (
                int(value) * 50
            )

        self.resize()

    # ----------------------------------------------------

    def resize(self, event=None):

        if not self.hwnd:
            return

        if not win32gui.IsWindow(self.hwnd):
            return

        viewport_w = self.viewport.winfo_width()
        viewport_h = self.viewport.winfo_height()

        app_w = self.virtual_width
        app_h = self.virtual_height

        max_x = max(
            app_w - viewport_w,
            0
        )

        max_y = max(
            app_h - viewport_h,
            0
        )

        self.offset_x = max(
            0,
            min(
                self.offset_x,
                max_x
            )
        )

        self.offset_y = max(
            0,
            min(
                self.offset_y,
                max_y
            )
        )

        pos_x = -self.offset_x
        pos_y = -self.offset_y

        # centrage horizontal
        if viewport_w > app_w:

            pos_x = (
                viewport_w - app_w
            ) // 2

        # centrage vertical
        if viewport_h > app_h:

            pos_y = (
                viewport_h - app_h
            ) // 2

        try:

            win32gui.MoveWindow(
                self.hwnd,
                pos_x,
                pos_y,
                app_w,
                app_h,
                True
            )

            self.update_scrollbars()

        except Exception:
            pass

    # ----------------------------------------------------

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
# Fenêtre principale
# ======================================================

root = tk.Tk()

root.title(
    "Dashboard Multi Applications"
)

screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()

root.geometry(
    f"{screen_width}x{screen_height}+0+0"
)

try:
    root.state("zoomed")
except Exception:
    pass


# ======================================================
# PANED WINDOWS
# ======================================================

main_paned = tk.PanedWindow(
    root,
    orient=tk.HORIZONTAL,
    sashwidth=12,
    sashrelief=tk.RAISED,
    showhandle=True,
    opaqueresize=True
)

main_paned.pack(
    fill="both",
    expand=True
)

left_paned = tk.PanedWindow(
    main_paned,
    orient=tk.VERTICAL,
    sashwidth=12,
    sashrelief=tk.RAISED,
    showhandle=True,
    opaqueresize=True
)

right_paned = tk.PanedWindow(
    main_paned,
    orient=tk.VERTICAL,
    sashwidth=12,
    sashrelief=tk.RAISED,
    showhandle=True,
    opaqueresize=True
)

main_paned.add(
    left_paned,
    minsize=200
)

main_paned.add(
    right_paned,
    minsize=200
)


# ======================================================
# FRAMES
# ======================================================

frame1 = tk.Frame(
    left_paned,
    width=800,
    height=500,
    bd=1,
    relief="solid"
)

frame2 = tk.Frame(
    left_paned,
    width=800,
    height=500,
    bd=1,
    relief="solid"
)

frame3 = tk.Frame(
    right_paned,
    width=800,
    height=500,
    bd=1,
    relief="solid"
)

frame4 = tk.Frame(
    right_paned,
    width=800,
    height=500,
    bd=1,
    relief="solid"
)

left_paned.add(
    frame1,
    minsize=100
)

left_paned.add(
    frame2,
    minsize=100
)

right_paned.add(
    frame3,
    minsize=100
)

right_paned.add(
    frame4,
    minsize=100
)

frames = [
    frame1,
    frame2,
    frame3,
    frame4
]


# ======================================================
# LAYOUT 50/50
# ======================================================

def init_layout():

    root.update_idletasks()

    total_width = root.winfo_width()
    total_height = root.winfo_height()

    try:

        main_paned.sash_place(
            0,
            total_width // 2,
            0
        )

        left_paned.sash_place(
            0,
            0,
            total_height // 2
        )

        right_paned.sash_place(
            0,
            0,
            total_height // 2
        )

    except Exception as e:

        print(
            f"Erreur layout : {e}"
        )


# ======================================================
# APPLICATIONS
# ======================================================

executables = [
    "C:\\Program Files (x86)\\VB\\Voicemeeter\\voicemeeter.exe",
    "C:\\Program Files (x86)\\AnyDesk\\AnyDesk.exe",
    "C:\\Program Files\\PuTTY\\putty.exe",
    "C:\\Program Files\\PuTTY\\putty.exe"
]

apps = []


def launch_apps():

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


# ======================================================
# INITIALISATION
# ======================================================

root.after(
    100,
    init_layout
)

root.after(
    500,
    launch_apps
)


# ======================================================
# FERMETURE
# ======================================================

def on_close():

    for app in apps:

        try:
            app.terminate()
        except:
            pass

    root.destroy()


root.protocol(
    "WM_DELETE_WINDOW",
    on_close
)

root.mainloop()