"""Start an entirely local, loopback-only PhD Radar server."""
import os, sys, socket, threading, webbrowser, time
from pathlib import Path
import urllib.request
from zoneinfo import ZoneInfo
import json

def main():
    os.chdir(Path(__file__).resolve().parent)
    from app import app
    import uvicorn
    from publish import published
    from playwright.sync_api import sync_playwright
    if '--self-test' in sys.argv:
        assert ZoneInfo('Europe/Stockholm')
        d=published()
        assert d['results'] or d['pending']
        assert Path('static/main.js').exists()
        assert callable(sync_playwright)
        print('Scanner runtime OK',d['time'])
        return
    # Use a stable origin for browser storage; don't silently choose a different profile.
    port=int(os.getenv('RADAR_PORT','8765'))
    url='http://127.0.0.1:'+str(port)+'/'
    def running():
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open(url+'api/status',timeout=2) as r:
                return json.load(r).get('app')=='PhD-Radar-Local'
        except Exception:return False
    if running():
        if '--no-browser' not in sys.argv:webbrowser.open(url)
        return
    def open_tab():
        for _ in range(80):
            if running():
                if '--no-browser' not in sys.argv:webbrowser.open(url)
                return
            time.sleep(0.25)
    print('PhD Radar | '+url+' | Ctrl+C to stop',flush=True)
    threading.Thread(target=open_tab,daemon=True).start()
    uvicorn.run(app,host='127.0.0.1',port=port,access_log=False,proxy_headers=False)
if __name__=='__main__':main()
