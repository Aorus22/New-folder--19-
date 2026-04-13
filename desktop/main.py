import webview
import os
import sys
import ctypes
import ctypes.wintypes
import threading
import time

user32 = ctypes.windll.user32
dwmapi = ctypes.windll.dwmapi

GWL_STYLE = -16
WS_CAPTION = 0x00C00000
WS_MAXIMIZEBOX = 0x00010000
WM_NCLBUTTONDOWN = 0x00A1
WM_NCHITTEST = 0x0084
HTCAPTION = 2
HTCLIENT = 1
HTMAXBUTTON = 9
SWP_FRAMECHANGED = 0x0020
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_ASYNCWINDOWPOS = 0x4000
SWP_NOACTIVATE = 0x0010

MAXIMIZE_STATE = {'maximized': False, 'restore_rect': None}
drag_state = {
    'active': False, 'start_x': 0, 'start_y': 0,
    'window_x': 0, 'window_y': 0, 'hwnd': None,
}
WINDOW_TITLE = "desktop-app"

class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

class MARGINS(ctypes.Structure):
    _fields_ = [("cxLeftWidth", ctypes.c_int), ("cxRightWidth", ctypes.c_int),
                ("cyTopHeight", ctypes.c_int), ("cyBottomHeight", ctypes.c_int)]

class MINMAXINFO(ctypes.Structure):
    _fields_ = [
        ("ptReserved", ctypes.wintypes.POINT), ("ptMaxSize", ctypes.wintypes.POINT),
        ("ptMaxPosition", ctypes.wintypes.POINT), ("ptMinTrackSize", ctypes.wintypes.POINT),
        ("ptMaxTrackSize", ctypes.wintypes.POINT),
    ]

def remove_titlebar(hwnd):
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    style &= ~WS_CAPTION
    style |= WS_MAXIMIZEBOX
    user32.SetWindowLongW(hwnd, GWL_STYLE, style)
    user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
        SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER)

# Store original wndproc and our new proc
_orig_wndproc = None
_new_wndproc = None

def setup_hit_test(hwnd):
    """Replace window proc to handle WM_NCHITTEST for Snap Layouts"""
    global _orig_wndproc, _new_wndproc

    WNDPROC = ctypes.WINFUNCTYPE(
        ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint,
        ctypes.wintypes.WPARAM, ctypes.wintypes.LPARAM)

    def wndproc(hwnd, msg, wParam, lParam):
        if msg == WM_NCHITTEST:
            x = ctypes.c_short(lParam & 0xFFFF).value
            y = ctypes.c_short((lParam >> 16) & 0xFFFF).value
            rect = RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            rel_x = x - rect.left
            rel_y = y - rect.top
            win_w = rect.right - rect.left

            if rel_y >= 0 and rel_y <= 32:
                max_btn_left = win_w - 46 * 2
                max_btn_right = win_w - 46
                if rel_x >= max_btn_left and rel_x < max_btn_right:
                    return HTMAXBUTTON
                return HTCAPTION

        return user32.CallWindowProcW(_orig_wndproc, hwnd, msg, wParam, lParam)

    _orig_wndproc = user32.GetWindowLongW(hwnd, -4)  # GWL_WNDPROC
    _new_wndproc = WNDPROC(wndproc)
    result = user32.SetWindowLongW(hwnd, -4, ctypes.cast(_new_wndproc, ctypes.c_void_p).value)
    print(f"[WNDPROC] orig={_orig_wndproc}, new set result={result}")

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
        rect = RECT()
        user32.GetWindowRect(self.hwnd, ctypes.byref(rect))
        drag_state['window_x'] = rect.left
        drag_state['window_y'] = rect.top
        VK_LBUTTON = 0x01
        while drag_state['active']:
            user32.GetCursorPos(ctypes.byref(pt))
            dx = pt.x - drag_state['start_x']
            dy = pt.y - drag_state['start_y']
            user32.SetWindowPos(self.hwnd, 0,
                drag_state['window_x'] + dx, drag_state['window_y'] + dy,
                0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_ASYNCWINDOWPOS)
            if not (user32.GetKeyState(VK_LBUTTON) & 0x8000):
                drag_state['active'] = False
                break
            time.sleep(0.001)

    def minimize_window(self):
        if self.hwnd: user32.ShowWindow(self.hwnd, 6)

    def maximize_window(self):
        if self.hwnd:
            if MAXIMIZE_STATE['maximized']:
                r = MAXIMIZE_STATE['restore_rect']
                if r:
                    MAXIMIZE_STATE['maximized'] = False
                    time.sleep(0.01)
                    user32.SetWindowPos(self.hwnd, 0, r['x'], r['y'], r['width'], r['height'],
                        SWP_NOZORDER | SWP_ASYNCWINDOWPOS)
            else:
                rect = RECT()
                user32.GetWindowRect(self.hwnd, ctypes.byref(rect))
                MAXIMIZE_STATE['restore_rect'] = {
                    'x': rect.left, 'y': rect.top,
                    'width': rect.right - rect.left, 'height': rect.bottom - rect.top}
                class MONITORINFO(ctypes.Structure):
                    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", ctypes.wintypes.RECT),
                               ("rcWork", ctypes.wintypes.RECT), ("dwFlags", ctypes.c_ulong)]
                hmon = user32.MonitorFromWindow(self.hwnd, 2)
                mi = MONITORINFO()
                mi.cbSize = ctypes.sizeof(MONITORINFO)
                user32.GetMonitorInfoA(hmon, ctypes.byref(mi))
                wa = mi.rcWork
                o = RECT()
                c = RECT()
                user32.GetWindowRect(self.hwnd, ctypes.byref(o))
                user32.GetClientRect(self.hwnd, ctypes.byref(c))
                bx = (o.right - o.left - (c.right - c.left)) // 2
                by = (o.bottom - o.top - (c.bottom - c.top)) // 2
                MAXIMIZE_STATE['maximized'] = True
                time.sleep(0.01)
                user32.SetWindowPos(self.hwnd, 0, wa.left - bx, wa.top - by,
                    (wa.right - wa.left) + bx*2, (wa.bottom - wa.top) + by*2,
                    SWP_NOZORDER | SWP_ASYNCWINDOWPOS)

    def close_window(self):
        import webview; webview.windows[0].destroy()

    def is_maximized(self):
        return MAXIMIZE_STATE['maximized']

def get_entry_path():
    if getattr(sys, 'frozen', False):
        if hasattr(sys, '_MEIPASS'):
            b = os.path.join(sys._MEIPASS, "frontend", "dist", "index.html")
            if os.path.exists(b): return b
        e = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "frontend", "dist", "index.html")
        if os.path.exists(e): return e
    else:
        e = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist", "index.html"))
        if os.path.exists(e): return e
    return os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frontend", "dist", "index.html"))

def main():
    entry = get_entry_path()
    if not os.path.exists(entry):
        print(f"Error: {entry} not found. Build your React app first.")
        sys.exit(1)

    api = Api()
    window = webview.create_window(
        title=WINDOW_TITLE, url=entry, js_api=api,
        frameless=False, resizable=True, width=1200, height=800,
        min_size=(600, 450), text_select=False)

    def on_shown():
        hwnd = user32.FindWindowW(None, WINDOW_TITLE)
        if hwnd:
            remove_titlebar(hwnd)
            api.set_hwnd(hwnd)
            setup_hit_test(hwnd)

        window.evaluate_js(
            'const s=document.createElement("style");'
            's.textContent="*::-webkit-scrollbar{width:8px}*.content-wrapper::-webkit-scrollbar-track{background:transparent}*.content-wrapper::-webkit-scrollbar-thumb{background:#555;border-radius:4px}";'
            'document.head.appendChild(s);')
        window.evaluate_js('''
            (function() {
                const dragArea = document.querySelector('.title-bar-drag-area');
                if (dragArea) {
                    dragArea.addEventListener('mousedown', function(e) {
                        if (e.button === 0 && window.pywebview && window.pywebview.api) {
                            e.preventDefault();
                            window.pywebview.api.drag_window(e.screenX, e.screenY, window.screenX, window.screenY);
                        }
                    });
                }
            })();
        ''')

    window.events.shown += on_shown
    webview.start()

if __name__ == "__main__":
    main()
