"""Integration test. Run against a fresh demo database only."""
import json
from urllib.request import Request,urlopen

def api(path,body=None):
    r=Request('http://127.0.0.1:8787/'+path,json.dumps(body).encode() if body is not None else None,{'Content-Type':'application/json'})
    with urlopen(r,timeout=45) as response: return json.load(response)

def main():
    assert not any(api('state').values()), 'Use an empty demo database to test'
    for i,(name,messages,score,tag) in enumerate([
        ('Ahmed',['Hi, I want to buy a property','1.5 million AED','Dubai Marina','Within 30 days','Yes please'],100,'Hot'),
        ('Sara',['I want to buy','AED 1,200,000','Downtown Dubai','90 days','No thanks'],50,'Warm'),
        ('Ali',['Looking to rent','80k AED','JVC','3 months','No'],20,'Cold')]):
        for j,text in enumerate(messages):
            payload=dict(name=name,phone='97100000000'+str(i+1),text=text,id=f'test.{i}.{j}')
            d=api('send',payload)
            print(d['execution'],name,d['stage'],d['score'],d['reply'],flush=True)
            assert d['next']==['budget','location','days','call',''][j]
        assert d['tag']==tag and d['score']==score
        assert api('send',payload)['duplicate']
    state=api('state')
    assert len(state['messages'])==15
    assert all(len(state[k])==3 for k in ('contacts','opportunities','queue'))
    assert state['contacts'][0]['fields']['budget']==1500000
    assert state['queue'][0]['action']=='Notify sales · priority callback'
    assert all('no call' in a['action'] for a in state['queue'][1:])
    print('PASS: three conversations, 15 executions, three retries deduplicated.')
if __name__=='__main__': main()
