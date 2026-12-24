import os,sqlite3,contextlib,zipfile
# Extrai a pasta static do zip, sem precisar de terminal
BASE=os.path.dirname(os.path.abspath(__file__))
ZIP=os.path.join(BASE,'jogo_shadow_sentinel.zip')
if os.path.exists(ZIP):
    with zipfile.ZipFile(ZIP) as z:
        z.extractall(BASE,[n for n in z.namelist() if n.startswith('static/')])
from flask import Flask,request,jsonify
from werkzeug.security import generate_password_hash as H,check_password_hash as C
from itsdangerous import URLSafeSerializer
app=Flask(__name__,static_folder='static',static_url_path='')
URL=os.getenv('DATABASE_URL')
sign=URLSafeSerializer(os.getenv('SECRET_KEY') or os.urandom(32).hex())
def q(sql,args=()):
    if URL:
        import psycopg2
        con=psycopg2.connect(URL)
    else: con=sqlite3.connect('local.db'); sql=sql.replace('%s','?')
    with contextlib.closing(con):
        cur=con.cursor();cur.execute(sql,args)
        rows=cur.fetchall() if cur.description else []
        con.commit();return rows
pk='SERIAL PRIMARY KEY' if URL else 'INTEGER PRIMARY KEY'
q('CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,pw TEXT,age INT,gold INT DEFAULT 0,diamonds INT DEFAULT 0)')
q(f'CREATE TABLE IF NOT EXISTS chat(id {pk},name TEXT,msg TEXT)')
@app.get('/')
def home(): return app.send_static_file('index.html')
@app.post('/api/<act>')
def auth(act):
    d=request.get_json(silent=True) or {}
    n=str(d.get('name','')).strip()[:16];p=str(d.get('pw',''))
    if len(n)<3 or len(p)<6: return jsonify(error='Nome com 3+ letras e senha com 6+'),400
    r=q('SELECT pw,gold,diamonds FROM users WHERE name=%s',(n,))
    if act=='register':
        if r or n.lower().startswith('convidado'): return jsonify(error='Nome já usado'),400
        age=str(d.get('age',''))
        if not age.isdigit() or not 0<int(age)<120: return jsonify(error='Idade inválida'),400
        q('INSERT INTO users(name,pw,age) VALUES(%s,%s,%s)',(n,H(p),int(age)));r=[(None,0,0)]
    elif not r or not C(r[0][0],p): return jsonify(error='Nome ou senha errados'),401
    return jsonify(name=n,gold=r[0][1],diamonds=r[0][2],token=sign.dumps(n))
@app.route('/chat',methods=['GET','POST'])
def chat():
    if request.method=='POST':
        d=request.get_json(silent=True) or {};m=str(d.get('msg','')).strip()[:120]
        try: n=sign.loads(d.get('token') or '')
        except Exception: n='Convidado'
        if m: q('INSERT INTO chat(name,msg) VALUES(%s,%s)',(n,m))
    return jsonify(q('SELECT name,msg FROM chat ORDER BY id DESC LIMIT 30')[::-1])
