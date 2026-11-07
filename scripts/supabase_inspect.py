import json,pathlib,httpx
auth=json.loads((pathlib.Path.home()/'.local/share/opencode/mcp-auth.json').read_text())['supabase']
tok=auth['tokens']['accessToken']; url=auth['serverUrl']
h={'Authorization':f'Bearer {tok}','Content-Type':'application/json','Accept':'application/json, text/event-stream'}
r=httpx.post(url,json={'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2024-11-05','capabilities':{},'clientInfo':{'name':'f','version':'1'}}},headers=h,timeout=30)
h['mcp-session-id']=r.headers.get('mcp-session-id')
httpx.post(url,json={'jsonrpc':'2.0','method':'notifications/initialized'},headers=h,timeout=30)
def call(i,name,args={}):
    r=httpx.post(url,json={'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':name,'arguments':args}},headers=h,timeout=60)
    t=r.json().get('result',{}).get('content',[{}])[0].get('text','') if r.status_code==200 else r.text[:500]
    print(name, t[:1500])
call(7,'execute_sql',{'query':"SELECT name, installed_version FROM pg_available_extensions WHERE name='vector'"})
call(8,'execute_sql',{'query':"SELECT extname FROM pg_extension"})
call(9,'get_advisors',{'type':'security'})
call(10,'list_tables',{'schemas':['public','auth','storage']})
