import os,sqlite3,contextlib
from flask import Flask,request,jsonify,send_from_directory,abort
from werkzeug.security import generate_password_hash as H,check_password_hash as C
from itsdangerous import URLSafeSerializer
app=Flask(__name__,static_folder=None)
URL=os.getenv('DATABASE_URL')
sign=URLSafeSerializer(os.getenv('SECRET_KEY') or os.urandom(32).hex())
def q(sql,args=()):
    if URL:
        import psycopg2
        con=psycopg2.connect(URL)
    else: con=sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(__file__)),'local.db')); sql=sql.replace('%s','?')
    with contextlib.closing(con):
        cur=con.cursor();cur.execute(sql,args)
        rows=cur.fetchall() if cur.description else []
        con.commit();return rows
q('CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,pw TEXT,age INT,gold INT DEFAULT 0,diamonds INT DEFAULT 0)')
HERE=os.path.dirname(os.path.abspath(__file__))
def send(name,*dirs):
    # aceita os arquivos soltos na raiz ou dentro das pastas static e static/a
    for d in dirs:
        folder=os.path.join(HERE,d)
        if os.path.isfile(os.path.join(folder,name)): return send_from_directory(folder,name)
    abort(404)
@app.get('/')
def home(): return send('index.html','.','static')
@app.get('/a/<name>')
def asset(name):
    if not name.endswith(('.glb','.jpg','.png')): abort(404)
    return send(name,'.','static/a')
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
