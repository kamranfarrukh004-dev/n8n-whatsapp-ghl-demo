"""Loopback-only WhatsApp simulator and mock APIs. n8n owns the workflow."""
import json, re, sqlite3, threading, uuid, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError

ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv("LEAD_DB", ROOT / "demo.sqlite"))
WEBHOOK = "http://127.0.0.1:5679/webhook/marina-leads"
lock = threading.Lock()
def connect():
    return sqlite3.connect(DB,timeout=8)
with connect() as db:
    for table in ('contacts','opportunities','queue','messages'):
        db.execute(f'CREATE TABLE IF NOT EXISTS {table} (key TEXT PRIMARY KEY, data TEXT NOT NULL)')

def read(db,table,key):
    row=db.execute(f'SELECT data FROM {table} WHERE key=?',(key,)).fetchone()
    return json.loads(row[0]) if row else {}

def save(db,table,key,data):
    db.execute(f'INSERT OR REPLACE INTO {table} VALUES (?,?)',(key,json.dumps(data)))

def extract(d):
    f=d['fields']
    s=d['text'].lower().replace(',','').strip(' .?!')
    if re.search(r'\b(buy|purchase|buying|khareedna)\b',s): f['intent']='Buy'
    elif re.search(r'\b(rent|lease|renting|kiraya)\b',s): f['intent']='Rent'
    amount=re.search(r'\b(\d+(?:\.\d+)?)\s*(million|m|k|lakh|lac|thousand)\b',s)
    if amount:
        f['budget']=round(float(amount[1])*dict(million=10**6,m=10**6,k=1000,lakh=100000,lac=100000,thousand=1000)[amount[2]])
    elif amount:=re.search(r'\b(\d{4,10})\b',s):
        f['budget']=int(amount[1])
    if not f.get('budget'): f.pop('budget',None)
    for key,value in [('marina','Dubai Marina'),('downtown','Downtown Dubai'),('jvc','JVC'),('business bay','Business Bay'),('palm jumeirah','Palm Jumeirah'),('jbr','JBR')]:
        if key in s: f['location']=value
    if d.get('next')=='location' and 'location' not in f and re.fullmatch('[a-z ]{3,40}',s) and s not in ('yes','not sure','hello','unknown'):
        f['location']=s.title()
    if time:=re.search(r'\b(\d{1,3})\s*(day|week|month|din)s?\b',s):
        if int(time[1]): f['days']=int(time[1])*dict(day=1,din=1,week=7,month=30)[time[2]]
    elif s in ('today','asap','immediately'): f['days']=1
    elif d.get('next')=='days' and re.fullmatch('[1-9][0-9]{0,2}',s): f['days']=int(s)
    if re.search(r"\b(no calls?|no callback|do not call|don't call|never call)\b",s) or s in ('no','no thanks','nahi'): f['call']=False
    elif s in ('yes','yes please','haan','sure') or re.search(r'\b(call me|please call|request a callback)\b',s): f['call']=True
    return d

def process(path,d):
    phone=d['phone']
    with connect() as db:
        if path=='/memory':
            prev=read(db,'contacts',phone)
            d.update(fields=prev.get('fields',{}),next=prev.get('next',''))
        elif path=='/extract': return extract(d)
        elif path=='/ghl/contact':
            d['contact']='C-'+phone[-6:]
            save(db,'contacts',phone,{k:d[k] for k in ('contact','phone','name','fields','score','points','tag','next')})
        elif path=='/ghl/opportunity':
            d['opportunity']='OP-'+phone[-6:]
            save(db,'opportunities',phone,{k:d[k] for k in ('opportunity','stage','contact')})
        elif path=='/ghl/queue':
            if d['next']: db.execute('DELETE FROM queue WHERE key=?',(phone,))
            else: save(db,'queue',phone,dict(action=d['action'],status='Queued',contact=d['contact']))
        elif path=='/whatsapp/send':
            save(db,'messages',d['id'],d)
        else: raise ValueError('Unknown route')
    return d

def submit(d):
    phone=d['phone']
    text=d['text'].strip()
    name=d['name'].strip()
    mid=d.get('id') or uuid.uuid4().hex
    if not re.fullmatch('[0-9]{8,15}',phone) or not 0<len(text)<=500 or not 0<len(name)<=60 or not re.fullmatch('[a-zA-Z0-9_.:-]{1,125}',mid):
        raise ValueError('Check the name, phone and message.')
    with lock:
        with connect() as db:
            old=read(db,'messages',mid)
            if old:
                if old['phone']!=phone or old['text']!=text: raise ValueError('Message ID already used')
                return dict(old,duplicate=True)
        payload={'object':'whatsapp_business_account','entry':[{'changes':[{'field':'messages','value':{
            'contacts':[{'profile':{'name':name},'wa_id':phone}],
            'messages':[{'id':mid,'from':phone,'type':'text','text':{'body':text}}]}}]}]}
        with urlopen(Request(WEBHOOK,json.dumps(payload).encode(),{'Content-Type':'application/json'}),timeout=35) as r:
            result=json.load(r)
        with connect() as db:
            if not read(db,'messages',mid): raise ValueError('No completed workflow. Check n8n.')
        return result

class Handler(BaseHTTPRequestHandler):
    def send(self,data,status=200):
        html=isinstance(data,bytes)
        body=data if html else json.dumps(data).encode()
        self.send_response(status)
        self.send_header('Content-Type',('text/html' if html else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path=='/': return self.send((ROOT/'index.html').read_bytes())
        if self.path=='/workflow': return self.send(json.loads((ROOT/'workflow.json').read_text()))
        if self.path=='/state':
            with connect() as db:
                return self.send({t:[json.loads(r[0]) for r in db.execute(f'SELECT data FROM {t} ORDER BY rowid')] for t in ('messages','contacts','opportunities','queue')})
        self.send({},404)
    def do_POST(self):
        if self.headers.get_content_type()!='application/json' or self.headers.get('Origin') not in (None,'http://127.0.0.1:8787','http://localhost:8787'):
            return self.send({},403)
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<32768: raise ValueError('Invalid body length')
            d=json.loads(self.rfile.read(length))
            if self.path=='/send': return self.send(submit(d))
            if self.path=='/reset':
                with lock,connect() as db:
                    for t in ('messages','contacts','opportunities','queue'): db.execute('DELETE FROM '+t)
                return self.send({})
            self.send(process(self.path,d))
        except (ValueError,KeyError,TypeError,AttributeError) as e: self.send(dict(error=str(e)),400)
        except (OSError,URLError) as e: self.send(dict(error='n8n webhook unavailable: '+str(e)),502)

if __name__=='__main__': ThreadingHTTPServer(('127.0.0.1',8787),Handler).serve_forever()
