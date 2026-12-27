import os
import threading
import urllib.request

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.webview import WebView

from app import app


def start_flask():
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)


class PosApkApp(App):
    def build(self):
        threading.Thread(target=start_flask, daemon=True).start()
        self.webview = WebView(url="about:blank")
        Clock.schedule_once(self._wait_and_load, 0.5)
        return self.webview

    def _wait_and_load(self, _dt):
        try:
            with urllib.request.urlopen("http://127.0.0.1:5000", timeout=1) as resp:
                if resp.status < 500:
                    self.webview.url = "http://127.0.0.1:5000"
                    return
        except Exception:
            pass
        Clock.schedule_once(self._wait_and_load, 0.5)


if __name__ == "__main__":
    PosApkApp().run()
