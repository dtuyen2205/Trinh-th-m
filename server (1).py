from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
import json, secrets, threading, time, os, re
from pathlib import Path
rooms={}; lock=threading.RLock()
ROLES=['Thủ phạm','Nhân chứng','Nhân viên','Khách hàng','Bảo vệ','Quản lý','Người giao hàng','Khách quen','Thu ngân','Điều tra viên']
CLUES=[['Camera cửa hàng mất tín hiệu lúc 22:10.','Một chiếc hộp trống được tìm thấy cạnh quầy.','Hóa đơn cuối cùng có một món hàng bị hủy.'],['Một người mặc áo khoác xanh đã ghé quầy.','Có tiếng chuông cửa sau khi camera tắt.','Người lấy hộp biết vị trí chìa khóa dự phòng.'],['Sổ giao ca ghi quản lý đã rời đi trước 22:00.','Một mẩu giấy ghi số tủ 04 nằm dưới quầy.','Trong tủ 04 có một thẻ ra vào.']]
# Fixed case: culprit is a randomly selected player; the case clues are neutral until reveal.
def clean(s): return str(s).strip()[:24]
def token(): return secrets.token_urlsafe(20)
def public(r,t):
 p=r['players'][t]; phase=r['phase']; out={'code':r['code'],'phase':phase,'host':r['host']==t,'name':p['name'],'players':[{'name':v['name'],'voted':k in r['votes']} for k,v in r['players'].items()], 'role':p.get('role') if phase else None,'clues':CLUES[:min(phase,2)] + ([['Thẻ ra vào tìm thấy trong tủ 04 mang tên: '+r['players'][r['culprit']]['name']+'.']] if phase>=3 else []) if phase else [],'vote':r['players'].get(r['votes'].get(t),{}).get('name'),'votes':len(r['votes'])}
 if phase==4:
  out['culprit']=r['players'][r['culprit']]['name']; out['results']=[{'name':v['name'],'role':v.get('role'),'votes':sum(x==k for x in r['votes'].values())} for k,v in r['players'].items()]
 return out
class H(BaseHTTPRequestHandler):
 def send(self,status,data,typ='application/json; charset=utf-8'):
  b=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type',typ); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  u=urlparse(self.path)
  if u.path=='/': return self.send(200,Path(__file__).with_name('index.html').read_bytes(),'text/html; charset=utf-8')
  if u.path=='/api/state':
   q=parse_qs(u.query); code=q.get('code',[''])[0]; t=q.get('token',[''])[0]
   with lock:
    r=rooms.get(code)
    if not r or t not in r['players']: return self.send(404,{'error':'Phòng hoặc người chơi không tồn tại.'})
    return self.send(200,public(r,t))
  self.send(404,{'error':'Không tìm thấy.'})
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n>4096: raise ValueError()
   d=json.loads(self.rfile.read(n)); action=d.get('action'); code=clean(d.get('code','')).upper(); t=d.get('token',''); name=clean(d.get('name',''))
   with lock:
    if action=='create':
     if not name: raise ValueError('Nhập tên nhân vật.')
     while True:
      code=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
      if code not in rooms: break
     t=token(); r={'code':code,'host':t,'phase':0,'players':{t:{'name':name}},'votes':{},'created':time.time()}; rooms[code]=r
    elif action=='join':
     r=rooms.get(code)
     if not r or r['phase']!=0: raise ValueError('Không tìm thấy phòng đang chờ.')
     if not name or any(p['name'].casefold()==name.casefold() for p in r['players'].values()): raise ValueError('Tên trống hoặc đã được dùng.')
     if len(r['players'])>=10: raise ValueError('Phòng đã đủ 10 người.')
     t=token(); r['players'][t]={'name':name}
    else:
     r=rooms.get(code)
     if not r or t not in r['players']: raise ValueError('Không tìm thấy phòng.')
     if action=='vote':
      target=next((k for k,p in r['players'].items() if p['name']==d.get('targetName')),None);
      if r['phase']!=3 or target not in r['players'] or target==t: raise ValueError('Phiếu bầu không hợp lệ.')
      r['votes'][t]=target
     elif action in ('start','next','reset'):
      if t!=r['host']: raise ValueError('Chỉ chủ phòng được điều khiển.')
      if action=='start':
       if r['phase'] or len(r['players'])<3: raise ValueError('Cần ít nhất 3 người chơi.')
       keys=list(r['players']); culprit=secrets.choice(keys); r['culprit']=culprit
       roles=ROLES[1:]; secrets.SystemRandom().shuffle(roles)
       for k in keys: r['players'][k]['role']='Thủ phạm' if k==culprit else roles.pop()
       r['phase']=1
      elif action=='next':
       if r['phase'] not in (1,2,3): raise ValueError('Chưa thể chuyển vòng.')
       r['phase']+=1
      else:
       if r['phase']!=4: raise ValueError('Chưa kết thúc.')
       r['phase']=0; r['votes']={}; r.pop('culprit',None)
       for p in r['players'].values(): p.pop('role',None)
     else: raise ValueError('Thao tác không hợp lệ.')
    return self.send(200,{'token':t,'state':public(r,t)})
  except (ValueError,TypeError,KeyError) as e: self.send(400,{'error':str(e) or 'Dữ liệu không hợp lệ.'})
if __name__=='__main__':
 print('Mở http://localhost:8000 | Cùng Wi-Fi: dùng IP máy chủ và cổng 8000',flush=True)
 ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8000'))),H).serve_forever()
