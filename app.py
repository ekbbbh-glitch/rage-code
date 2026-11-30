import os,sqlite3,hashlib,secrets,json,hmac,urllib.request,urllib.error,re
from flask import Flask,request,jsonify,session,send_from_directory
from werkzeug.middleware.proxy_fix import ProxyFix
app=Flask(__name__,static_folder='.',static_url_path='')
app.secret_key=os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.wsgi_app=ProxyFix(app.wsgi_app,x_for=1,x_proto=1)
DB=os.environ.get('DATABASE_PATH','/var/data/ragecode.db')
os.makedirs(os.path.dirname(DB) or '.',exist_ok=True)
def db():
 c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;return c
def init():
 c=db();c.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT NOT NULL)');c.execute('CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,name TEXT NOT NULL,payload TEXT NOT NULL,updated TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(user_id,name))');c.commit();c.close()
init()
def who():
 uid=session.get('uid')
 if not uid:return None
 c=db();u=c.execute('SELECT id,email FROM users WHERE id=?',(uid,)).fetchone();c.close()
 return dict(u) if u else None
@app.get('/')
def home():return send_from_directory('.', 'index.html')
@app.get('/api/health')
def health():return jsonify(ok=True,ai=bool(os.environ.get('OPENAI_API_KEY')))
@app.post('/api/register')
def register():
 d=request.get_json(silent=True) or {};email=str(d.get('email','')).strip().lower();pw=str(d.get('password',''))
 if '@' not in email or len(pw)<8:return jsonify(error='Geçerli e-posta ve en az 8 karakterli parola gerekli.'),400
 salt=secrets.token_hex(16);hashed=hashlib.pbkdf2_hmac('sha256',pw.encode(),salt.encode(),260000).hex()
 try:
  c=db();cur=c.execute('INSERT INTO users(email,password) VALUES(?,?)',(email,salt+':'+hashed));c.commit();c.close();session['uid']=cur.lastrowid
 except sqlite3.IntegrityError:return jsonify(error='Bu e-posta zaten kayıtlı.'),409
 return jsonify(user=who())
@app.post('/api/login')
def login():
 d=request.get_json(silent=True) or {};email=str(d.get('email','')).strip().lower();pw=str(d.get('password',''))
 c=db();u=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone();c.close()
 if not u:return jsonify(error='E-posta veya parola hatalı.'),401
 salt,old=u['password'].split(':',1);new=hashlib.pbkdf2_hmac('sha256',pw.encode(),salt.encode(),260000).hex()
 if not hmac.compare_digest(new,old):return jsonify(error='E-posta veya parola hatalı.'),401
 session.clear();session['uid']=u['id'];return jsonify(user=who())
@app.post('/api/logout')
def logout():session.clear();return jsonify(ok=True)
@app.get('/api/me')
def me():return jsonify(user=who())
@app.post('/api/projects')
def save_project():
 u=who()
 if not u:return jsonify(error='Giriş gerekli.'),401
 d=request.get_json(silent=True) or {};name=str(d.get('name','Projem'))[:100];payload=json.dumps({'files':d.get('files',{}),'current':d.get('current','')})
 c=db();c.execute('INSERT INTO projects(user_id,name,payload) VALUES(?,?,?) ON CONFLICT(user_id,name) DO UPDATE SET payload=excluded.payload,updated=CURRENT_TIMESTAMP',(u['id'],name,payload));c.commit();c.close();return jsonify(ok=True)
@app.get('/api/projects')
def list_projects():
 u=who()
 if not u:return jsonify(error='Giriş gerekli.'),401
 c=db();rows=c.execute('SELECT name,payload,updated FROM projects WHERE user_id=? ORDER BY updated DESC',(u['id'],)).fetchall();c.close()
 return jsonify(projects=[{'name':r['name'],**json.loads(r['payload']),'updated':r['updated']} for r in rows])
@app.post('/api/ai')
def ai():
 if not who():return jsonify(error='RAGE AI için önce giriş yap.'),401
 key=os.environ.get('OPENAI_API_KEY')
 if not key:return jsonify(error='RAGE AI etkinleştirmek için Render ortam değişkenlerine OPENAI_API_KEY ekle.'),503
 d=request.get_json(silent=True) or {};prompt=str(d.get('prompt',''))[:5000];code=str(d.get('code',''))[:12000];filename=str(d.get('filename',''))
 body={'model':os.environ.get('OPENAI_MODEL','gpt-4o-mini'),'messages':[{'role':'system','content':'Sen RAGE CODE içinde çalışan uzman yazılım asistanısın. Türkçe cevap ver. Kod değişikliği istenirse tam dosyayı tek bir kod bloğunda ver.'},{'role':'user','content':f'Dosya: {filename}\nKod:\n{code}\nİstek: {prompt}'}],'temperature':0.3}
 req=urllib.request.Request(os.environ.get('OPENAI_BASE_URL','https://api.openai.com/v1')+'/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
 try:
  with urllib.request.urlopen(req,timeout=90) as res:data=json.loads(res.read())
  reply=data['choices'][0]['message']['content'];ticks=chr(96)*3;m=re.search(ticks+r'(?:[a-zA-Z0-9_+-]+)?\s*\n([\s\S]*?)'+ticks,reply)
  return jsonify(reply=reply,code=m.group(1) if m else None)
 except urllib.error.HTTPError as e:return jsonify(error='AI sağlayıcısı hata verdi: '+e.read().decode(errors='ignore')[:400]),502
 except Exception as e:return jsonify(error='AI bağlantı hatası: '+str(e)[:250]),502
@app.get('/<path:path>')
def static_files(path):
 if path.startswith('api/'):return jsonify(error='Bulunamadı'),404
 return send_from_directory('.',path)
if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.environ.get('PORT',10000)))
