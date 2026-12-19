from threading import Thread
import webbrowser,time,requests,os
from brief_contract import VERSION
url='http://127.0.0.1:'+os.getenv('GUM_PORT','8765')
def ready():
    try:return 'rows' in requests.get(url+'/api/state',timeout=2).json()
    except Exception:return False
if 'GUM_PORT' not in os.environ:
    # Avoid serving the new digest controls against an older mail API.
    for port in range(8765,8775):
        url=f'http://127.0.0.1:{port}'
        state=requests.get(url+'/api/state',timeout=5).json() if ready() else {}
        if not state or (state.get('briefVersion')==VERSION and state.get('briefReplay')):
            os.environ['GUM_PORT']=str(port)
            break
def show():
    for i in range(25):
        if ready():
            webbrowser.open(url)
            return
        time.sleep(1)
if ready():webbrowser.open(url)
else:
    import app
    from waitress import serve
    app.init()
    print('Local GUM monitor',url,'Press Ctrl+C to stop.',flush=True)
    Thread(target=show,daemon=True).start()
    serve(app.app,host='127.0.0.1',port=app.PORT,threads=6)
