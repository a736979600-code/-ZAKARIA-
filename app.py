import os, sqlite3, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("K2_SECRET_KEY") or secrets.token_hex(32)
DB = os.environ.get("K2_DB_PATH", "/tmp/k2_management.db")
ADMIN = os.environ.get("K2_ADMIN_USERNAME", "admin")
PASSWORD = os.environ.get("K2_ADMIN_PASSWORD", "ChangeMe-Now-2026!")

MODULES = {
 "customers": ("العملاء", ["name","phone","city","notes"]),
 "contracts": ("العقود", ["customer","number","amount","status"]),
 "receipts": ("سندات القبض", ["customer","amount","method","date"]),
 "items": ("الأصناف والمخزون", ["name","sku","quantity","unit"]),
 "purchases": ("المشتريات", ["supplier","number","amount","date"]),
 "installations": ("التركيبات", ["customer","site","team","status"]),
 "maintenance": ("الصيانة", ["customer","issue","technician","status"]),
 "measurements": ("رفع المقاسات", ["customer","project","site","status"]),
 "invoices": ("الفواتير", ["number","customer","subtotal","vat","total"]),
 "journal": ("القيود اليومية", ["date","description","debit","credit"]),
}
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
 c=db()
 c.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT NOT NULL)")
 c.execute("CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY AUTOINCREMENT, module TEXT, data TEXT, created TEXT)")
 if not c.execute("SELECT 1 FROM users WHERE username=?",(ADMIN,)).fetchone():
  c.execute("INSERT INTO users VALUES (?,?)",(ADMIN,generate_password_hash(PASSWORD)))
 c.commit(); c.close()
init()
def login_required(f):
 @wraps(f)
 def w(*a,**k):
  if not session.get("user"): return redirect(url_for("login"))
  return f(*a,**k)
 return w
BASE = """<!doctype html><html lang=ar dir=rtl><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>K2 Smart Management</title>
<style>body{margin:0;background:#f3f4f6;color:#202124;font-family:Arial}header{background:#202124;color:#fff;padding:18px 5%;display:flex;justify-content:space-between}main{max-width:1100px;margin:28px auto;padding:0 16px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px}.card{background:white;border:1px solid #ddd;border-radius:12px;padding:18px}.card a{color:#222;text-decoration:none;font-weight:bold}.muted{color:#777;font-size:13px}input,button{padding:11px;border:1px solid #bbb;border-radius:7px;margin:5px;max-width:100%}button{background:#222;color:white;cursor:pointer}table{width:100%;background:white;border-collapse:collapse}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:right}.warn{background:#fff4d6;padding:12px;border-radius:8px;margin-bottom:15px}</style>
<header><b>K2 | الإدارة الذكية</b><span>{% if session.user %}{{session.user}} · <a style='color:white' href='/logout'>خروج</a>{% endif %}</span></header><main>{% with messages=get_flashed_messages() %}{% for m in messages %}<p>{{m}}</p>{% endfor %}{% endwith %}{{content|safe}}</main></html>"""
def page(content, **kw): return render_template_string(BASE,content=render_template_string(content,**kw))
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  c=db(); u=c.execute("SELECT * FROM users WHERE username=?",(request.form.get("username",""),)).fetchone(); c.close()
  if u and check_password_hash(u["password"],request.form.get("password","")):
   session["user"]=u["username"]; return redirect("/")
  flash("بيانات الدخول غير صحيحة")
 return page("<div class=card style='max-width:380px;margin:50px auto'><h2>تسجيل الدخول</h2><form method=post><input name=username placeholder='اسم المستخدم' required><br><input type=password name=password placeholder='كلمة المرور' required><br><button>دخول</button></form></div>")
@app.get("/logout")
def logout(): session.clear(); return redirect("/login")
@app.get("/")
@login_required
def home():
 cards="".join(f"<div class=card><a href='/{k}'>{v[0]}</a><p class=muted>إدارة ومتابعة السجلات</p></div>" for k,v in MODULES.items())
 return page("<div class=warn><b>نسخة تجريبية:</b> لا تدخل بيانات عملاء أو مبالغ حقيقية. التخزين الحالي مؤقت وقد يُمسح عند إعادة تشغيل الاستضافة.</div><h2>لوحة التحكم</h2><div class=grid>"+cards+"</div>")

import json
from werkzeug.utils import secure_filename

@app.route("/measurements", methods=["GET", "POST"])
@login_required
def measurements():
    if request.method == "POST":
        customer = request.form.get("customer", "").strip()
        phone = request.form.get("phone", "").strip()
        project = request.form.get("project", "").strip()
        site = request.form.get("site", "").strip()
        technician = request.form.get("technician", "").strip()
        notes = request.form.get("notes", "").strip()
        names = request.form.getlist("door_name[]")
        widths = request.form.getlist("width[]")
        heights = request.form.getlist("height[]")
        thicknesses = request.form.getlist("thickness[]")
        openings = request.form.getlist("opening[]")
        sides = request.form.getlist("side[]")
        doors = []
        for i, name in enumerate(names):
            doors.append({
                "name": name.strip(),
                "width_cm": widths[i] if i < len(widths) else "",
                "height_cm": heights[i] if i < len(heights) else "",
                "thickness_cm": thicknesses[i] if i < len(thicknesses) else "",
                "opening": openings[i] if i < len(openings) else "",
                "side": sides[i] if i < len(sides) else ""
            })
        photos = []
        upload_dir = os.environ.get("K2_UPLOAD_PATH", "/tmp/k2_measurement_uploads")
        os.makedirs(upload_dir, exist_ok=True)
        for f in request.files.getlist("photos"):
            if f and f.filename:
                safe = secure_filename(f.filename)
                filename = secrets.token_hex(8) + "_" + safe
                f.save(os.path.join(upload_dir, filename))
                photos.append(filename)
        payload = {"customer":customer,"phone":phone,"project":project,"site":site,
                   "technician":technician,"notes":notes,"doors":doors,"photos":photos,
                   "status":"جديد"}
        c=db()
        c.execute("INSERT INTO records(module,data,created) VALUES(?,?,?)",
                  ("measurements", json.dumps(payload, ensure_ascii=False), datetime.now().isoformat(timespec="minutes")))
        c.commit()
        c.close()
        flash("تم حفظ طلب رفع المقاسات.")
        return redirect("/measurements")
    c=db()
    rows=c.execute("SELECT id,data,created FROM records WHERE module='measurements' ORDER BY id DESC").fetchall()
    c.close()
    entries=[]
    for row in rows:
        try: entries.append((row["id"], json.loads(row["data"]), row["created"]))
        except Exception: pass
    return page("""
    <p><a href="/">← الرئيسية</a></p>
    <h2>رفع مقاسات الأبواب</h2>
    <div class="warn">تنبيه: النسخة الحالية تحفظ البيانات في قاعدة النظام الحالية، وملفات الصور على مساحة مؤقتة. لا تستخدمها للبيانات التشغيلية قبل إعداد تخزين دائم.</div>
    <div class="card">
    <form method="post" enctype="multipart/form-data">
      <h3>بيانات العميل والموقع</h3>
      <label>اسم العميل</label><br><input name="customer" required style="width:95%">
      <label>رقم الجوال</label><br><input name="phone" inputmode="tel" style="width:95%">
      <label>اسم المشروع / رقم العقد</label><br><input name="project" style="width:95%">
      <label>عنوان الموقع</label><br><input name="site" style="width:95%">
      <label>فني القياسات</label><br><input name="technician" style="width:95%">
      <hr><h3>الأبواب والمقاسات</h3>
      <div id="doors">
        <section class="door" style="border:1px solid #ddd;padding:12px;border-radius:9px;margin:10px 0">
          <b>الباب 1</b><br>
          <label>اسم / رقم الباب</label><br><input name="door_name[]" placeholder="مثال: غرفة النوم" required>
          <label>العرض (سم)</label><br><input name="width[]" type="number" step="0.1" min="0" required>
          <label>الارتفاع (سم)</label><br><input name="height[]" type="number" step="0.1" min="0" required>
          <label>السماكة (سم)</label><br><input name="thickness[]" type="number" step="0.1" min="0">
          <label>اتجاه الفتح</label><br><select name="opening[]"><option>للداخل</option><option>للخارج</option></select>
          <label>جهة المفصلات</label><br><select name="side[]"><option>يمين</option><option>يسار</option><option>غير محدد</option></select>
        </section>
      </div>
      <button type="button" onclick="addDoor()">+ إضافة باب</button>
      <hr><h3>صور الموقع والفتحات</h3>
      <input type="file" name="photos" accept="image/*" capture="environment" multiple>
      <label>ملاحظات الفني</label><br><textarea name="notes" rows="3" style="width:95%"></textarea><br>
      <button type="submit">حفظ طلب المقاسات</button>
    </form></div>
    <h3>طلبات رفع المقاسات السابقة</h3>
    {% for id,d,created in entries %}
      <div class="card" style="margin:10px 0">
       <b>#{{id}} — {{d.customer}}</b> <span class="muted">{{created[:16]}}</span>
       <p>المشروع: {{d.project or '—'}} · الموقع: {{d.site or '—'}}</p>
       <p>عدد الأبواب: {{d.doors|length}} · الحالة: {{d.status}}</p>
       {% for door in d.doors %}
        <p>{{door.name}}: عرض {{door.width_cm}} سم × ارتفاع {{door.height_cm}} سم · سماكة {{door.thickness_cm or '—'}} · {{door.opening}} · المفصلات {{door.side}}</p>
       {% endfor %}
       <p class="muted">الصور المرفقة: {{d.photos|length}}</p>
      </div>
    {% else %}<p class="muted">لا توجد طلبات حتى الآن.</p>{% endfor %}
    <script>
    let doorCount=1;
    function addDoor(){
      doorCount++;
      const wrap=document.createElement('section');
      wrap.className='door';
      wrap.style='border:1px solid #ddd;padding:12px;border-radius:9px;margin:10px 0';
      wrap.innerHTML='<b>الباب '+doorCount+'</b><br><label>اسم / رقم الباب</label><br><input name="door_name[]" required placeholder="مثال: مجلس"><label>العرض (سم)</label><br><input name="width[]" type="number" min="0" step="0.1" required><label>الارتفاع (سم)</label><br><input name="height[]" type="number" min="0" step="0.1" required><label>السماكة (سم)</label><br><input name="thickness[]" type="number" min="0" step="0.1"><label>اتجاه الفتح</label><br><select name="opening[]"><option>للداخل</option><option>للخارج</option></select><label>جهة المفصلات</label><br><select name="side[]"><option>يمين</option><option>يسار</option><option>غير محدد</option></select>';
      document.getElementById('doors').appendChild(wrap);
    }
    </script>
    """, entries=entries)

\n@app.route("/<module>",methods=["GET","POST"])
@login_required
def module(module):
 if module not in MODULES: return redirect("/")
 title, fields=MODULES[module]
 if request.method=="POST":
  vals=[request.form.get(x,"").strip() for x in fields]
  c=db(); c.execute("INSERT INTO records(module,data,created) VALUES(?,?,?)",(module," | ".join(vals),datetime.now().isoformat(timespec="minutes"))); c.commit(); c.close(); return redirect("/"+module)
 c=db(); rows=c.execute("SELECT id,data,created FROM records WHERE module=? ORDER BY id DESC",(module,)).fetchall(); c.close()
 inputs="".join(f"<label>{x}</label><br><input name='{x}' required><br>" for x in fields)
 table="<table><tr><th>#</th><th>البيانات</th><th>التاريخ</th></tr>"+"".join(f"<tr><td>{r['id']}</td><td>{r['data']}</td><td>{r['created'][:16]}</td></tr>" for r in rows)+"</table>"
 return page(f"<p><a href='/'>← الرئيسية</a></p><h2>{title}</h2><div class=card><form method=post>{inputs}<button>حفظ</button></form></div><h3>السجلات</h3>{table}")
@app.get("/healthz")
def health(): return {"status":"ok","app":"K2 Smart Management"}
