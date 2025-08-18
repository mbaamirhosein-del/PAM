import os
import time
import webbrowser

import uvicorn


def main() -> None:
    os.makedirs('data/uploads', exist_ok=True)
    os.makedirs('data/outputs', exist_ok=True)
    # Open browser shortly after server starts
    def open_browser():
        for _ in range(20):
            time.sleep(0.2)
        try:
            webbrowser.open('http://127.0.0.1:8000')
        except Exception:
            pass

    import threading

    threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run('server:app', host='127.0.0.1', port=8000, reload=False, workers=1)


if __name__ == '__main__':
    main()

