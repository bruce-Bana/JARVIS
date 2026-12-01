"""Explicit permission gates for browser and desktop actions."""
import os
import webbrowser
from urllib.parse import urlparse

class PermissionDenied(RuntimeError): pass

class PermissionGate:
    def __init__(self, confirmer=None):
        self.confirmer=confirmer or (lambda action,details: False)
    def require(self, action, details=""):
        if not self.confirmer(action,details):
            raise PermissionDenied("Permission was not granted for: "+action)

class ComputerController:
    """Minimal guarded controls. Desktop automation is optional and never runs silently."""
    def __init__(self, gate):
        self.gate=gate
    def open_url(self,url):
        parsed=urlparse(str(url))
        if parsed.scheme not in ("https","http") or not parsed.netloc:
            raise ValueError("Only valid HTTP or HTTPS URLs can be opened.")
        self.gate.require("open_browser",url)
        return webbrowser.open(url,new=2)
    def screenshot(self):
        self.gate.require("capture_screen","Capture the current desktop")
        try: import pyautogui
        except ImportError as exc: raise RuntimeError("Install the optional pyautogui package to enable screenshots.") from exc
        return pyautogui.screenshot()
    def click(self,x,y):
        self.gate.require("desktop_click",f"x={int(x)}, y={int(y)}")
        try: import pyautogui
        except ImportError as exc: raise RuntimeError("Install the optional pyautogui package to enable desktop control.") from exc
        pyautogui.click(int(x),int(y))
    def type_text(self,text):
        value=str(text)
        if len(value)>2000: raise ValueError("Text input is limited to 2,000 characters.")
        self.gate.require("desktop_type",value[:120])
        try: import pyautogui
        except ImportError as exc: raise RuntimeError("Install the optional pyautogui package to enable desktop control.") from exc
        pyautogui.write(value,interval=0.01)
