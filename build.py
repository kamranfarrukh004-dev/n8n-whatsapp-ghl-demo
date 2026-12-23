"""Generate the importable n8n workflow using only built-in nodes."""
import json, uuid
from pathlib import Path
nodes=[]
links={}
def node(name,kind,version,params,**more):
    if nodes:
        links[nodes[-1]['name']]={'main':[[dict(node=name,type='main',index=0)]]}
    nodes.append(dict(name=name,type='n8n-nodes-base.'+kind,typeVersion=version,
                      id=str(uuid.uuid5(uuid.NAMESPACE_URL,name)),position=[200+220*len(nodes),320],
                      parameters=params,**more))
def code(name,script):
    node(name,'code',2,{'jsCode':script})
def api(name,path):
    node(name,'httpRequest',4.2,dict(method='POST',url='http://127.0.0.1:8787/'+path,
         sendBody=True,contentType='raw',rawContentType='application/json',body='={{ JSON.stringify($json) }}',
         options={'timeout':5000}),retryOnFail=True,maxTries=3,waitBetweenTries=500)
node('WhatsApp webhook','webhook',2,dict(httpMethod='POST',path='marina-leads',responseMode='lastNode',options={}),
     webhookId='9ac958fb-7332-4053-b126-83429405ceab')
code('Read message',"""const event = $input.first().json.body.entry[0].changes[0].value;
const msg = event.messages[0];
if (msg.type !== 'text' || !msg.text.body.trim() || !msg.id || !/^\\d{8,15}$/.test(msg.from)) throw Error('Expected a text message with id and phone');
return [{json:{id:msg.id, phone:msg.from, name:event.contacts[0].profile.name,
 text:msg.text.body.trim(), execution:String($execution.id)}}];""")
api('Load conversation','memory')
api('Extract fields (mock AI)','extract')
code('Score and qualify',"""const d = $input.first().json;
const f = d.fields;
const points = {budget: f.budget > 1000000 ? 30 : 0, timeline: f.days <= 30 && f.days > 0 ? 30 : 0,
 location: f.location ? 20 : 0, call: f.call === true ? 20 : 0};
d.points = points;
d.score = Object.values(points).reduce((a,b)=>a+b,0);
d.tag = d.score >= 80 ? 'Hot' : d.score >= 50 ? 'Warm' : 'Cold';
const questions = {intent:'Are you looking to buy or rent?', budget:'What is your budget in AED?',
 location:'Which area do you prefer? Try Dubai Marina, Downtown Dubai or JVC.',
 days:'How soon do you want to move forward? For example, 30 days.',
 call:'Would you like a consultant to call you? Please reply yes or no.'};
d.next = Object.keys(questions).find(k=>f[k] == null) || '';
d.stage = d.next ? 'Qualifying' : d.tag === 'Hot' ? 'Hot lead' : d.tag === 'Warm' ? 'Follow-up' : 'Nurture';
d.action = d.next ? 'Awaiting reply' : f.call ? 'Notify sales · callback requested' :
 d.tag === 'Hot' ? 'Notify sales · no call' : d.tag === 'Warm' ? 'Review in 24 hours · no call' : 'Nurture · no call';
d.reply = questions[d.next] || (f.call ? 'Thanks! Your callback request is in the sales queue.' : 'Thanks! I’ve saved your preferences. No call requested.');
if (!d.next && d.tag === 'Hot') d.action = f.call ? 'Notify sales · priority callback' : d.action;
return [{json:d}];""")
api('Upsert GHL contact','ghl/contact')
api('Update opportunity','ghl/opportunity')
api('Queue next action','ghl/queue')
api('Send mock reply','whatsapp/send')
Path(__file__).with_name('workflow.json').write_text(json.dumps(dict(name='Marina | WhatsApp to GHL (local demo)',
 id='MarinaDemo123456',active=False,nodes=nodes,connections=links,settings={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none'}),indent=2))
