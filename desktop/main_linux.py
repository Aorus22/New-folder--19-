import webview
import os
import sys
import threading
import time

WINDOW_TITLE = "desktop-app"

class Api:
    def __init__(self):
        self.window = None
        self._maximized = False
        self._restore_size = None

    def set_window(self, window):
        self.window = window

    def drag_window(self, start_x, start_y, window_x, window_y):
        # Linux doesn't support native drag - this is handled by JS
        pass

    def minimize_window(self):
        if self.window:
            try:
                self.window.minimize()
            except Exception as e:
                print(f"[MINIMIZE] Error: {e}")

    def maximize_window(self):
        if self.window:
            try:
                if self._maximized:
                    self.window.restore()
                    self._maximized = False
                else:
                    try:
                        w = self.window.width
                        h = self.window.height
                        self._restore_size = {'width': w, 'height': h}
                    except:
                        pass
                    self.window.toggle_fullscreen()
                    self._maximized = True
            except Exception as e:
                print(f"[MAXIMIZE] Error: {e}")

    def close_window(self):
        if self.window:
            self.window.destroy()

    def is_maximized(self):
        return self._maximized


def get_entry_path():
    if getattr(sys, 'frozen', False):
        if hasattr(sys, '_MEIPASS'):
            bundled = os.path.join(sys._MEIPASS, "frontend", "dist", "index.html")
            if os.path.exists(bundled):
                return bundled
        base_dir = os.path.dirname(os.path.abspath(sys.executable))
        entry = os.path.join(base_dir, "frontend", "dist", "index.html")
        if os.path.exists(entry):
            return entry
    else:
        base = os.path.dirname(os.path.abspath(__file__))
        entry = os.path.abspath(os.path.join(base, "..", "frontend", "dist", "index.html"))
        if os.path.exists(entry):
            return entry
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
        frameless=True,
        resizable=True,
        width=1200,
        height=800,
        min_size=(600, 450),
        text_select=False,
    )

    def on_shown():
        api.set_window(window)
        # Setup drag via JS for Linux
        window.evaluate_js('''
            (function() {
                let dragArea = document.querySelector('.title-bar-drag-area');
                if (dragArea) {
                    dragArea.addEventListener('mousedown', function(e) {
                        if (e.button === 0 && window.pywebview && window.pywebview.api) {
                            e.preventDefault();
                            window.pywebview.api.drag_window(
                                e.screenX, e.screenY, window.screenX, window.screenY
                            );
                        }
                    });
                }
            })();
        ''')

    window.events.shown += on_shown
    webview.start()


if __name__ == "__main__":
    main()
