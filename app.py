"""
Start FINAI:   python app.py      (or double-click run.bat)
The browser opens http://127.0.0.1:5000 automatically.
"""
import os
import socket
import sys
import threading
import webbrowser

from finai import create_app


def port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def main():
    port = int(os.environ.get("FINAI_PORT", "5000"))
    url = f"http://127.0.0.1:{port}"

    # Windows lets a second server start on a busy port, and the OLD one keeps
    # answering (showing old pages). So stop here with a clear message instead.
    if port_in_use(port):
        print(f"\n  Another program is already running on port {port}.")
        print("  It is probably an older FINAI window. Close every other FINAI (black) window")
        print("  and run this again. If you cannot find it, restart your computer.\n")
        return 1

    app = create_app()
    print(f"\n  FINAI is running - open {url} in your browser.")
    print("  Keep this window open. Press CTRL+C to stop.\n")
    if not os.environ.get("FINAI_NO_BROWSER"):
        threading.Timer(1.5, webbrowser.open, args=[url]).start()
    # debug=False keeps memory use low and avoids the auto-reloader's second process.
    app.run(host="127.0.0.1", port=port, debug=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
