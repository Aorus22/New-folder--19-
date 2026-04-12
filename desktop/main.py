import webview
import os
import sys
import ctypes
import ctypes.wintypes
import threading
import time

user32 = ctypes.windll.user32

GWL_STYLE = -16
WS_CAPTION = 0x00C00000
WM_NCLBUTTONDOWN = 0x00A1
HTCAPTION = 2
SWP_FRAMECHANGED = 0x0020
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_ASYNCWINDOWPOS = 0x4000
SWP_NOACTIVATE = 0x0010

MAXIMIZE_STATE = {'maximized': False, 'restore_rect': None}

drag_state = {
    'active': False,
    'start_x': 0,
    'start_y': 0,
    'window_x': 0,
    'window_y': 0,
    'hwnd': None,
}

WINDOW_TITLE = "desktop-app"


def remove_titlebar(hwnd):
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    style &= ~WS_CAPTION
    user32.SetWindowLongW(hwnd, GWL_STYLE, style)
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
        SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER)


class Api:
    def __init__(self):
        self.hwnd = None

    def set_hwnd(self, hwnd):
        self.hwnd = hwnd
        drag_state['hwnd'] = hwnd

    def drag_window(self, start_x, start_y, window_x, window_y):
        if self.hwnd:
            drag_state['active'] = True
            drag_state['start_x'] = start_x
            drag_state['start_y'] = start_y
            drag_state['window_x'] = window_x
            drag_state['window_y'] = window_y
            drag_state['hwnd'] = self.hwnd

            t = threading.Thread(target=self._drag_loop, daemon=True)
            t.start()
            return True
        return False

    def _drag_loop(self):
        time.sleep(0.005)

        pt = ctypes.wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        drag_state['start_x'] = pt.x
        drag_state['start_y'] = pt.y

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long),
                       ("top", ctypes.c_long),
                       ("right", ctypes.c_long),
                       ("bottom", ctypes.c_long)]
        rect = RECT()
        user32.GetWindowRect(self.hwnd, ctypes.byref(rect))
        drag_state['window_x'] = rect.left
        drag_state['window_y'] = rect.top

        VK_LBUTTON = 0x01
        while drag_state['active']:
            user32.GetCursorPos(ctypes.byref(pt))

            dx = pt.x - drag_state['start_x']
            dy = pt.y - drag_state['start_y']

            new_x = drag_state['window_x'] + dx
            new_y = drag_state['window_y'] + dy

            user32.SetWindowPos(self.hwnd, 0, new_x, new_y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_ASYNCWINDOWPOS)

            if not (user32.GetKeyState(VK_LBUTTON) & 0x8000):
                drag_state['active'] = False
                break

            time.sleep(0.001)

    def minimize_window(self):
        if self.hwnd:
            user32.ShowWindow(self.hwnd, 6)

    def maximize_window(self):
        if self.hwnd:
            if MAXIMIZE_STATE['maximized']:
                restore_rect = MAXIMIZE_STATE['restore_rect']
                if restore_rect:
                    MAXIMIZE_STATE['maximized'] = False
                    time.sleep(0.01)
                    user32.SetWindowPos(
                        self.hwnd, 0,
                        restore_rect['x'], restore_rect['y'],
                        restore_rect['width'], restore_rect['height'],
                        SWP_NOZORDER | SWP_ASYNCWINDOWPOS
                    )
            else:
                class RECT(ctypes.Structure):
                    _fields_ = [("left", ctypes.c_long),
                               ("top", ctypes.c_long),
                               ("right", ctypes.c_long),
                               ("bottom", ctypes.c_long)]

                rect = RECT()
                user32.GetWindowRect(self.hwnd, ctypes.byref(rect))
                MAXIMIZE_STATE['restore_rect'] = {
                    'x': rect.left,
                    'y': rect.top,
                    'width': rect.right - rect.left,
                    'height': rect.bottom - rect.top
                }

                class MONITORINFO(ctypes.Structure):
                    _fields_ = [("cbSize", ctypes.c_ulong),
                               ("rcMonitor", ctypes.wintypes.RECT),
                               ("rcWork", ctypes.wintypes.RECT),
                               ("dwFlags", ctypes.c_ulong)]

                hmon = user32.MonitorFromWindow(self.hwnd, 2)
                mi = MONITORINFO()
                mi.cbSize = ctypes.sizeof(MONITORINFO)
                user32.GetMonitorInfoA(hmon, ctypes.byref(mi))

                work_area = mi.rcWork

                class RECT_CL(ctypes.Structure):
                    _fields_ = [("left", ctypes.c_long),
                               ("top", ctypes.c_long),
                               ("right", ctypes.c_long),
                               ("bottom", ctypes.c_long)]

                outer = RECT_CL()
                client = RECT_CL()
                user32.GetWindowRect(self.hwnd, ctypes.byref(outer))
                user32.GetClientRect(self.hwnd, ctypes.byref(client))

                border_x = (outer.right - outer.left - (client.right - client.left)) // 2
                border_y = (outer.bottom - outer.top - (client.bottom - client.top)) // 2

                MAXIMIZE_STATE['maximized'] = True
                time.sleep(0.01)

                user32.SetWindowPos(
                    self.hwnd, 0,
                    work_area.left - border_x,
                    work_area.top - border_y,
                    (work_area.right - work_area.left) + (border_x * 2),
                    (work_area.bottom - work_area.top) + (border_y * 2),
                    SWP_NOZORDER | SWP_ASYNCWINDOWPOS
                )

    def close_window(self):
        import webview
        webview.windows[0].destroy()

    def is_maximized(self):
        return MAXIMIZE_STATE['maximized']


def get_entry_path():
    if getattr(sys, 'frozen', False):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(base, "..", "frontend", "dist", "index.html"))


def main():
    entry = get_entry_path()

    if not os.path.exists(entry):
        print(f"Error: {entry} not found. Build your React app first.")
        sys.exit(1)

    api = Api()
    window = webview.create_window(
        title=WINDOW_TITLE,
        url=entry,
        js_api=api,
        frameless=False,
        resizable=True,
        width=1200,
        height=800,
        min_size=(600, 450),
        text_select=False,
    )

    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long),
                   ("top", ctypes.c_long),
                   ("right", ctypes.c_long),
                   ("bottom", ctypes.c_long)]

    _good_size = [1200, 800]  # [width, height] - only updated when valid

    def on_shown():
        hwnd = user32.FindWindowW(None, WINDOW_TITLE)
        if hwnd:
            remove_titlebar(hwnd)
            api.set_hwnd(hwnd)
            rect = RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            _good_size[0] = rect.right - rect.left
            _good_size[1] = rect.bottom - rect.top

        window.evaluate_js(
            'const s=document.createElement("style");'
            's.textContent="*::-webkit-scrollbar{width:8px}*.content-wrapper::-webkit-scrollbar-track{background:transparent}*.content-wrapper::-webkit-scrollbar-thumb{background:#555;border-radius:4px}";'
            'document.head.appendChild(s);'
        )

        window.evaluate_js('''
            (function() {
                const dragArea = document.querySelector('.title-bar-drag-area');
                if (dragArea) {
                    dragArea.addEventListener('mousedown', function(e) {
                        if (e.button === 0 && window.pywebview && window.pywebview.api) {
                            e.preventDefault();
                            window.pywebview.api.drag_window(
                                e.screenX, e.screenY,
                                window.screenX, window.screenY
                            );
                        }
                    });
                }
            })();
        ''')

        # Start resize constraint thread
        _start_constraint(hwnd)

    def _start_constraint(hwnd):
        def loop():
            while True:
                if not MAXIMIZE_STATE['maximized'] and api.hwnd:
                    rect = RECT()
                    user32.GetWindowRect(hwnd, ctypes.byref(rect))
                    outer_w = rect.right - rect.left
                    outer_h = rect.bottom - rect.top

                    client = RECT()
                    user32.GetClientRect(hwnd, ctypes.byref(client))
                    client_w = client.right - client.left
                    client_h = client.bottom - client.top
                    border_x = (outer_w - client_w) // 2
                    border_y = (outer_h - client_h) // 2

                    min_width = 600
                    max_ratio = 3 / 4

                    max_client_w = max(outer_w - 2 * border_x, 0)
                    max_client_h = int(max_client_w * max_ratio)
                    max_outer_h = max_client_h + 2 * border_y

                    violated = outer_h > max_outer_h + 1 or outer_w < min_width

                    if violated:
                        # Update good size then force back
                        if outer_w >= min_width:
                            good_w = outer_w
                        else:
                            good_w = min_width
                        
                        good_client_w = good_w - 2 * border_x
                        good_client_h = int(good_client_w * max_ratio)
                        good_h = good_client_h + 2 * border_y
                        
                        _good_size[0] = good_w
                        _good_size[1] = good_h
                        
                        # Force back immediately
                        user32.SetWindowPos(
                            hwnd, 0,
                            0, 0, good_w, good_h,
                            SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE
                        )
                        window.resize(good_w, good_h)
                    else:
                        # Valid size - update good size
                        _good_size[0] = outer_w
                        _good_size[1] = outer_h

                time.sleep(0.003)

        t = threading.Thread(target=loop, daemon=True)
        t.start()

    window.events.shown += on_shown
    webview.start()


if __name__ == "__main__":
    main()
