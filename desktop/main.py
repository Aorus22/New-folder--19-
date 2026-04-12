import webview
import os
import sys
import ctypes

user32 = ctypes.windll.user32

GWL_STYLE = -16
WS_CAPTION = 0x00C00000
WS_MAXIMIZEBOX = 0x00010000
WM_NCLBUTTONDOWN = 0x00A1
WM_SYSCOMMAND = 0x0112
HTCAPTION = 2
SC_MAXIMIZE = 0xF030
SC_RESTORE = 0xF120
SWP_FRAMECHANGED = 0x0020
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOZORDER = 0x0004
SWP_ASYNCWINDOWPOS = 0x4000

# For maximize/restore
MAXIMIZE_STATE = {'maximized': False, 'restore_rect': None}
CONSTRAINTS_ENABLED = True

# For dragging
import threading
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
            
            # Start drag thread
            t = threading.Thread(target=self._drag_loop, daemon=True)
            t.start()
            return True
        return False
    
    def _drag_loop(self):
        import time
        
        # Wait one frame for mouse event to finish, then get stable initial position
        time.sleep(0.005)
        
        # Re-read current cursor position as the true start
        pt = ctypes.wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        drag_state['start_x'] = pt.x
        drag_state['start_y'] = pt.y
        
        # Re-read window position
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
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004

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
            SW_MINIMIZE = 6
            user32.ShowWindow(self.hwnd, SW_MINIMIZE)
    
    def maximize_window(self):
        print(f"DEBUG maximize_window called, hwnd={self.hwnd}, maximized={MAXIMIZE_STATE['maximized']}")
        if self.hwnd:
            if MAXIMIZE_STATE['maximized']:
                # Restore
                restore_rect = MAXIMIZE_STATE['restore_rect']
                print(f"DEBUG restoring, restore_rect={restore_rect}")
                if restore_rect:
                    MAXIMIZE_STATE['maximized'] = False
                    # Small delay to ensure state is set
                    import time
                    time.sleep(0.01)
                    result = user32.SetWindowPos(
                        self.hwnd, 0,
                        restore_rect['x'], restore_rect['y'],
                        restore_rect['width'], restore_rect['height'],
                        SWP_NOZORDER | SWP_ASYNCWINDOWPOS
                    )
                    print(f"DEBUG SetWindowPos restore result={result}")
            else:
                # Save current position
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
                print(f"DEBUG saving rect: {MAXIMIZE_STATE['restore_rect']}")
                
                # Get monitor work area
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
                print(f"DEBUG work area: left={work_area.left}, top={work_area.top}, right={work_area.right}, bottom={work_area.bottom}")
                
                # Calculate border thickness from current window
                class RECT_CL(ctypes.Structure):
                    _fields_ = [("left", ctypes.c_long),
                               ("top", ctypes.c_long),
                               ("right", ctypes.c_long),
                               ("bottom", ctypes.c_long)]
                
                outer = RECT_CL()
                client = RECT_CL()
                user32.GetWindowRect(self.hwnd, ctypes.byref(outer))
                user32.GetClientRect(self.hwnd, ctypes.byref(client))
                
                outer_w = outer.right - outer.left
                outer_h = outer.bottom - outer.top
                client_w = client.right - client.left
                client_h = client.bottom - client.top
                
                border_x = (outer_w - client_w) // 2
                border_y = (outer_h - client_h) // 2
                
                print(f"DEBUG border thickness: x={border_x}, y={border_y}, outer={outer_w}x{outer_h}, client={client_w}x{client_h}")
                
                # Set size to work area + border compensation
                MAXIMIZE_STATE['maximized'] = True
                import time
                time.sleep(0.01)
                
                result = user32.SetWindowPos(
                    self.hwnd, 0,
                    work_area.left - border_x,
                    work_area.top - border_y,
                    (work_area.right - work_area.left) + (border_x * 2),
                    (work_area.bottom - work_area.top) + (border_y * 2),
                    SWP_NOZORDER | SWP_ASYNCWINDOWPOS
                )
                print(f"DEBUG SetWindowPos maximize result={result}")
    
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

    def on_shown():
        hwnd = user32.FindWindowW(None, WINDOW_TITLE)
        if hwnd:
            remove_titlebar(hwnd)
            api.set_hwnd(hwnd)

        window.evaluate_js(
            'const s=document.createElement("style");'
            's.textContent="*::-webkit-scrollbar{width:8px}*.content-wrapper::-webkit-scrollbar-track{background:transparent}*.content-wrapper::-webkit-scrollbar-thumb{background:#555;border-radius:4px}";'
            'document.head.appendChild(s);'
        )
        
        # Setup drag via event listener (minimize/maximize/close handled by frontend)
        window.evaluate_js('''
            (function() {
                const dragArea = document.querySelector('.title-bar-drag-area');
                if (dragArea) {
                    dragArea.addEventListener('mousedown', function(e) {
                        if (e.button === 0 && window.pywebview && window.pywebview.api) {
                            e.preventDefault();
                            window.pywebview.api.drag_window(
                                e.screenX,
                                e.screenY,
                                window.screenX,
                                window.screenY
                            );
                        }
                    });
                }
            })();
        ''')

    def on_resize(width, height):
        # Skip constraints when maximized
        if MAXIMIZE_STATE['maximized']:
            print(f"DEBUG on_resize skipped - window is maximized ({width}x{height})")
            return

        print(f"DEBUG on_resize called: {width}x{height}")
        min_width = 600
        max_ratio = 3 / 4  # height must not exceed 3/4 of width
        if width < min_width:
            width = min_width
        max_height = int(width * max_ratio)
        if height > max_height:
            print(f"DEBUG on_resize constraining height from {height} to {max_height}")
            window.resize(width, max_height)

    window.events.shown += on_shown
    window.events.resized += on_resize
    webview.start()


if __name__ == "__main__":
    main()
