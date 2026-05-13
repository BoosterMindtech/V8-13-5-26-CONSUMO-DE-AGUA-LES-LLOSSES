
import streamlit as st
import pandas as pd
import sqlite3
import hashlib
from datetime import date
from io import BytesIO
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle
import plotly.graph_objects as go

st.set_page_config(page_title="Aigues Les Lloses", page_icon="💧", layout="wide")

# Ocultar solo footer y botón de deploy; no tocar sidebar ni header
st.markdown("""
<style>
  footer {visibility:hidden;}
  .stDeployButton {display:none;}
</style>
""", unsafe_allow_html=True)


# ── TEMA CLARO + COLORES BOOSTER-MT ──────────────────────────────────────────
C_BG    = "#f5f7fa"
C_CARD  = "#ffffff"
C_BLUE  = "#00aaff"
C_DBLUE = "#0077cc"
C_GREEN = "#00c853"
C_GRAY  = "#6b7280"
C_DARK  = "#1a202c"
C_RED   = "#e53e3e"
C_BORD  = "#e2e8f0"

st.markdown(f"""
<style>
  html, body, .stApp {{ background-color:{C_BG} !important; color:{C_DARK} !important; }}
  section[data-testid="stSidebar"] {{ background-color:{C_CARD} !important; border-right:1px solid {C_BORD}; }}
  .stButton>button {{
    background:linear-gradient(135deg,{C_BLUE},{C_DBLUE});
    color:white; border:none; border-radius:8px; font-weight:600; padding:.45rem 1.2rem;
  }}
  .stButton>button:hover {{ opacity:.85; }}
  div[data-testid="stMetric"] {{
    background:{C_CARD}; border:1px solid {C_BORD}; border-radius:10px;
    padding:.8rem 1rem; box-shadow:0 1px 4px rgba(0,0,0,.06);
  }}
  div[data-testid="stMetric"] label {{ color:{C_GRAY} !important; font-size:.8rem; }}
  div[data-testid="stMetric"] [data-testid="stMetricValue"] {{ color:{C_DARK} !important; }}
  .stTabs [data-baseweb="tab-list"] {{ background:{C_CARD}; border-radius:8px; border:1px solid {C_BORD}; }}
  .stTabs [data-baseweb="tab"] {{ color:{C_GRAY}; }}
  .stTabs [aria-selected="true"] {{ color:{C_BLUE} !important; border-bottom:2px solid {C_BLUE}; }}
  .block-container {{ padding-top:1.5rem; }}
  h1,h2,h3 {{ color:{C_DARK}; }}
  .card {{
    background:{C_CARD}; border:1px solid {C_BORD}; border-radius:10px;
    padding:1rem 1.2rem; margin-bottom:.8rem; box-shadow:0 1px 4px rgba(0,0,0,.05);
  }}
  .logo-title {{ color:{C_BLUE}; font-size:1.2rem; font-weight:800; letter-spacing:.5px; }}
  .logo-sub   {{ color:{C_GRAY}; font-size:.78rem; }}
  .badge-admin  {{ background:{C_BLUE}; color:white; border-radius:12px; padding:2px 10px; font-size:.75rem; }}
  .badge-vecino {{ background:{C_GREEN}; color:white; border-radius:12px; padding:2px 10px; font-size:.75rem; }}
  .stDataFrame {{ border-radius:8px; border:1px solid {C_BORD}; }}
  input[type="text"], input[type="password"] {{
    background:{C_CARD} !important; border:1px solid {C_BORD} !important;
    border-radius:8px !important; color:{C_DARK} !important;
  }}
</style>
""", unsafe_allow_html=True)

DB = "lloses.db"

# ── IDIOMAS ───────────────────────────────────────────────────────────────────
LANG = {
  "es": {
    "months":["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"],
    "app_title":"Gestión Aguas Les Lloses","menu_consums":"📊 Consumos","menu_veins":"👥 Vecinos",
    "menu_fact":"🧾 Facturación","menu_cfg":"⚙️ Configuración","menu_myfact":"🧾 Mis Facturas",
    "menu_mycons":"📊 Mis Consumos","login_title":"Acceso","login_user":"Usuario","login_pass":"Contraseña",
    "login_btn":"Entrar","login_err":"Usuario o contraseña incorrectos","logout":"Cerrar sesión",
    "year":"Año","month":"Mes","neighbor":"Vecino","total":"Total","download_pdf":"⬇️ Descargar PDF",
    "send_all":"Enviar todas las facturas por email","save":"Guardar","add":"Añadir","name":"Nombre",
    "address":"Dirección","email":"Email","no_email":"✉️ Correo postal","list":"Listado",
    "add_neighbor":"Añadir vecino","register_reading":"Registrar lectura","tariff":"Tarifa €/m³",
    "fixed_fee":"Cuota fija (€)","vat":"IVA (%)","saved_ok":"Guardado correctamente",
    "sent_ok":"facturas enviadas","smtp_cfg":"Configuración SMTP","smtp_host":"Servidor SMTP",
    "smtp_port":"Puerto","smtp_user":"Email remitente","smtp_pass":"Contraseña",
    "new_year":"Crear nuevo año","no_data":"Sin datos para este período.",
    "view_per_neighbor":"Por vecino","view_accumulated":"Acumulado total",
    "monthly_chart":"Evolución mensual","bar_chart":"Comparativa mensual por barras",
    "invoice_period":"Facturas de","total_billed":"Total facturado",
    "concept":"Concepto","quantity":"Cantidad","unit_price":"Precio unitario","amount":"Importe",
    "fixed_service":"Cuota fija de servicio","tax_base":"Base imponible","total_pay":"TOTAL A PAGAR",
    "thanks":"Gracias por su colaboración en el uso responsable del agua.",
    "payment_info":"Pago: domiciliación bancaria o transferencia IBAN ES00 0000 0000 0000 0000 0000",
    "search_neighbor":"🔍 Buscar vecino...",
    "role_admin":"Administrador","role_vecino":"Vecino",
    "client":"Cliente","issue_date":"Fecha emisión","invoice_number":"Nº Factura",
  },
  "ca": {
    "months":["Gener","Febrer","Març","Abril","Maig","Juny","Juliol","Agost","Setembre","Octubre","Novembre","Desembre"],
    "app_title":"Gestió Aigues Les Lloses","menu_consums":"📊 Consums","menu_veins":"👥 Veïns",
    "menu_fact":"🧾 Facturació","menu_cfg":"⚙️ Configuració","menu_myfact":"🧾 Les meves factures",
    "menu_mycons":"📊 Els meus consums","login_title":"Accés","login_user":"Usuari","login_pass":"Contrasenya",
    "login_btn":"Entrar","login_err":"Usuari o contrasenya incorrectes","logout":"Tancar sessió",
    "year":"Any","month":"Mes","neighbor":"Veí","total":"Total","download_pdf":"⬇️ Descarregar PDF",
    "send_all":"Enviar totes les factures per email","save":"Guardar","add":"Afegir","name":"Nom",
    "address":"Adreça","email":"Email","no_email":"✉️ Correu postal","list":"Llistat",
    "add_neighbor":"Afegir veí","register_reading":"Registrar lectura","tariff":"Tarifa €/m³",
    "fixed_fee":"Quota fixa (€)","vat":"IVA (%)","saved_ok":"Guardat correctament",
    "sent_ok":"factures enviades","smtp_cfg":"Configuració SMTP","smtp_host":"Servidor SMTP",
    "smtp_port":"Port","smtp_user":"Email remitent","smtp_pass":"Contrasenya",
    "new_year":"Crear nou any","no_data":"Sense dades per aquest període.",
    "view_per_neighbor":"Per veí","view_accumulated":"Acumulat total",
    "monthly_chart":"Evolució mensual","bar_chart":"Comparativa mensual en barres",
    "invoice_period":"Factures de","total_billed":"Total facturat",
    "concept":"Concepte","quantity":"Quantitat","unit_price":"Preu unitari","amount":"Import",
    "fixed_service":"Quota fixa de servei","tax_base":"Base imposable","total_pay":"TOTAL A PAGAR",
    "thanks":"Gràcies per la seva col·laboració en l'ús responsable de l'aigua.",
    "payment_info":"Pagament: domiciliació bancària o transferència IBAN ES00 0000 0000 0000 0000 0000",
    "search_neighbor":"🔍 Cercar veí...",
    "role_admin":"Administrador","role_vecino":"Veí",
    "client":"Client","issue_date":"Data emissió","invoice_number":"Nº Factura",
  }
}

def T(k): return LANG[st.session_state.get("lang","es")].get(k,k)
def months(): return T("months")

# ── DB ────────────────────────────────────────────────────────────────────────
def init_db():
    con = sqlite3.connect(DB); cur = con.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, role TEXT, vecino_id INTEGER DEFAULT NULL)")
    cur.execute("CREATE TABLE IF NOT EXISTS vecinos (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT, direccion TEXT, email TEXT, tiene_email INTEGER DEFAULT 1)")
    cur.execute("CREATE TABLE IF NOT EXISTS consumos (id INTEGER PRIMARY KEY AUTOINCREMENT, vecino_id INTEGER, anyo INTEGER, mes INTEGER, m3 REAL, fuente TEXT DEFAULT 'manual')")
    cur.execute("CREATE TABLE IF NOT EXISTS tarifas (id INTEGER PRIMARY KEY, precio_m3 REAL DEFAULT 0.85, cuota_fija REAL DEFAULT 5.0, iva REAL DEFAULT 0.10)")
    cur.execute("INSERT OR IGNORE INTO tarifas VALUES (1,0.85,5.0,0.10)")
    cur.execute("INSERT OR IGNORE INTO users (username,password,role) VALUES (?,?,?)",("admin",hashlib.sha256("admin123".encode()).hexdigest(),"admin"))
    if cur.execute("SELECT COUNT(*) FROM vecinos").fetchone()[0] == 0:
        demo = [
            ("Joan Puig","Carrer Major 1","joan@exemple.com",1),
            ("Maria Sala","Carrer Major 3","maria@exemple.com",1),
            ("Pere Font","Carrer del Pi 2","",0),
            ("Anna Roca","Plaça Església 4","anna@exemple.com",1),
            ("Jordi Mas","Carrer Nou 7","jordi@exemple.com",1),
            ("Rosa Vidal","Carrer del Molí 5","",0),
            ("Lluís Serra","Carrer Major 12","lluis@exemple.com",1),
            ("Núria Bosch","Carrer Bosc 3","nuria@exemple.com",1),
            ("Miquel Tort","Carrer Alt 8","",0),
            ("Teresa Vila","Plaça Nova 2","teresa@exemple.com",1),
        ]
        cur.executemany("INSERT INTO vecinos (nombre,direccion,email,tiene_email) VALUES (?,?,?,?)", demo)
        import random; random.seed(42)
        ids = [r[0] for r in cur.execute("SELECT id FROM vecinos").fetchall()]
        for vid in ids:
            for mes in range(1,13):
                cur.execute("INSERT INTO consumos (vecino_id,anyo,mes,m3,fuente) VALUES (?,?,?,?,?)",(vid,2025,mes,round(random.uniform(4,18),2),"demo"))
            vname = cur.execute("SELECT nombre FROM vecinos WHERE id=?",(vid,)).fetchone()[0]
            uname = vname.lower().replace(" ",".").replace("à","a").replace("è","e").replace("ú","u").replace("ï","i").replace("ü","u").replace("·","")[:14]
            cur.execute("INSERT OR IGNORE INTO users (username,password,role,vecino_id) VALUES (?,?,?,?)",(uname,hashlib.sha256("vecino123".encode()).hexdigest(),"vecino",vid))
    con.commit(); con.close()

def dbcon(): return sqlite3.connect(DB)
def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()

def check_login(u,p):
    con=dbcon(); r=con.execute("SELECT id,role,vecino_id FROM users WHERE username=? AND password=?",(u,hash_pw(p))).fetchone(); con.close(); return r

# ── PDF ───────────────────────────────────────────────────────────────────────
def make_pdf(row, mes, anyo, m3, pm3, cf, iva, lang="es"):
    L = LANG[lang]
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    # Header blanco con franja azul booster
    c.setFillColor(colors.HexColor("#f5f7fa")); c.rect(0,H-90,W,90,fill=1,stroke=0)
    c.setFillColor(colors.HexColor("#00aaff")); c.rect(0,H-90,6,90,fill=1,stroke=0)
    c.setFillColor(colors.HexColor("#00aaff")); c.setFont("Helvetica-Bold",17)
    c.drawString(22,H-38,"Ajuntament de Les Lloses")
    c.setFillColor(colors.HexColor("#6b7280")); c.setFont("Helvetica",9)
    c.drawString(22,H-54,"Servei Municipal d'Aigues")
    c.drawString(22,H-66,"C/ Major s/n · 08512 Les Lloses")
    c.drawString(22,H-78,"aigues@leslloses.cat  |  938 000 000")
    # Franja título
    c.setFillColor(colors.HexColor("#00aaff")); c.rect(0,H-120,W,28,fill=1,stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold",11)
    nf = "FAC-{}-{:02d}-{:03d}".format(anyo,mes,row["id"])
    c.drawString(22,H-111,"{} {} {}".format(L["invoice_period"].upper(),L["months"][mes-1].upper(),anyo))
    c.drawRightString(W-22,H-111,"Ref: "+nf)
    # Datos cliente
    c.setFillColor(colors.HexColor("#f0f4fa")); c.rect(22,H-195,W-44,62,fill=1,stroke=0)
    c.setFillColor(colors.HexColor("#00aaff")); c.setFont("Helvetica-Bold",8)
    c.drawString(30,H-143,L["client"].upper())
    c.setFillColor(colors.HexColor("#1a202c")); c.setFont("Helvetica",10)
    c.drawString(30,H-157,str(row.get("nombre","")))
    c.drawString(30,H-170,str(row.get("direccion","") or ""))
    if row.get("email"): c.drawString(30,H-183,str(row["email"]))
    c.setFillColor(colors.HexColor("#6b7280")); c.setFont("Helvetica",9)
    c.drawRightString(W-30,H-143,"{}: {}".format(L["invoice_number"],nf))
    c.drawRightString(W-30,H-157,"{}: {}".format(L["issue_date"],date.today().strftime("%d/%m/%Y")))
    # Tabla
    sub=round(m3*pm3+cf,2); iva_e=round(sub*iva,2); total=round(sub+iva_e,2)
    data=[
        [L["concept"],L["quantity"],L["unit_price"],L["amount"]],
        ["{} {} {}".format("Consum",L["months"][mes-1],anyo),"{:.2f} m3".format(m3),"{:.4f} EUR/m3".format(pm3),"{:.2f} EUR".format(m3*pm3)],
        [L["fixed_service"],"1","{:.2f} EUR".format(cf),"{:.2f} EUR".format(cf)],
        ["","",L["tax_base"],"{:.2f} EUR".format(sub)],
        ["","","IVA ({}%)".format(int(iva*100)),"{:.2f} EUR".format(iva_e)],
        ["","",L["total_pay"],"{:.2f} EUR".format(total)],
    ]
    t=Table(data,colWidths=[215,80,110,95])
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#00aaff")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("FONTNAME",(0,1),(-1,-1),"Helvetica"),
        ("FONTSIZE",(0,0),(-1,-1),9),
        ("ALIGN",(1,0),(-1,-1),"RIGHT"),
        ("GRID",(0,0),(-1,-3),0.3,colors.HexColor("#e2e8f0")),
        ("ROWBACKGROUNDS",(0,1),(-1,-3),[colors.white,colors.HexColor("#f0f4fa")]),
        ("FONTNAME",(2,-2),(-1,-1),"Helvetica-Bold"),
        ("BACKGROUND",(0,-1),(-1,-1),colors.HexColor("#e6f7ff")),
        ("TEXTCOLOR",(0,-1),(-1,-1),colors.HexColor("#0077cc")),
        ("LINEABOVE",(0,-2),(-1,-2),1,colors.HexColor("#00aaff")),
    ]))
    t.wrapOn(c,W,H); t.drawOn(c,22,H-460)
    # Pie
    c.setFillColor(colors.HexColor("#f5f7fa")); c.rect(0,0,W,50,fill=1,stroke=0)
    c.setFillColor(colors.HexColor("#00aaff")); c.rect(0,48,W,2,fill=1,stroke=0)
    c.setFillColor(colors.HexColor("#6b7280")); c.setFont("Helvetica",8)
    c.drawString(22,34,L["thanks"])
    c.drawString(22,22,L["payment_info"])
    c.setFillColor(colors.HexColor("#00aaff"))
    c.drawString(22,10,"Booster MT · Les Lloses · "+date.today().strftime("%d/%m/%Y"))
    c.save(); buf.seek(0)
    # Nombre del fichero: MES-ANYO_NombreVecino.pdf
    nombre_vec = str(row.get("nombre","vecino")).replace(" ","_")
    nombre_fichero = "{}-{}_{}.pdf".format(L["months"][mes-1],anyo,nombre_vec)
    return buf, nf, total, nombre_fichero

def send_email_fn(to,name,nf,mes,anyo,buf,cfg,lang="es"):
    L=LANG[lang]
    try:
        msg=MIMEMultipart(); msg["From"]=cfg["user"]; msg["To"]=to
        msg["Subject"]="Factura Aigues Les Lloses - {} {}".format(L["months"][mes-1],anyo)
        msg.attach(MIMEText("Benvolgut/da {},\n\nAdjuntem la factura {} del mes de {} {}.\n\nAjuntament de Les Lloses".format(name,nf,L["months"][mes-1],anyo),"plain"))
        p=MIMEBase("application","octet-stream"); p.set_payload(buf.read())
        encoders.encode_base64(p); p.add_header("Content-Disposition","attachment; filename={}.pdf".format(nf))
        msg.attach(p)
        s=smtplib.SMTP(cfg["host"],cfg["port"]); s.starttls(); s.login(cfg["user"],cfg["password"])
        s.sendmail(cfg["user"],to,msg.as_string()); s.quit(); return True,""
    except Exception as e: return False,str(e)

# ── CHARTS ────────────────────────────────────────────────────────────────────
def chart_line(df_v,vname,lang):
    MES=LANG[lang]["months"]; df_v=df_v.sort_values("mes"); df_v["Mes"]=df_v["mes"].apply(lambda x:MES[x-1])
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=df_v["Mes"],y=df_v["m3"],mode="lines+markers",
        line=dict(color="#00aaff",width=3),marker=dict(size=8,color="#0077cc"),
        fill="tozeroy",fillcolor="rgba(0,170,255,0.08)",name=vname))
    fig.update_layout(paper_bgcolor="white",plot_bgcolor="#f8fafc",font=dict(color="#1a202c"),height=300,
        xaxis=dict(gridcolor="#e2e8f0"),yaxis=dict(gridcolor="#e2e8f0",title="m³"),
        margin=dict(l=40,r=10,t=10,b=40))
    return fig

def chart_bar(df_mes,lang):
    COLORS=["#00aaff","#0077cc","#00c853","#f59e0b","#8b5cf6","#ef4444","#06b6d4","#ec4899","#84cc16","#f97316"]
    fig=go.Figure(go.Bar(x=df_mes["nombre"],y=df_mes["m3"],marker_color=COLORS[:len(df_mes)],
        text=df_mes["m3"].round(1),textposition="outside"))
    fig.update_layout(paper_bgcolor="white",plot_bgcolor="#f8fafc",font=dict(color="#1a202c"),height=300,
        xaxis=dict(gridcolor="#e2e8f0"),yaxis=dict(gridcolor="#e2e8f0",title="m³"),
        margin=dict(l=40,r=10,t=10,b=80))
    return fig

def chart_acumulat(df_all,lang):
    MES=LANG[lang]["months"]; tot=df_all.groupby("mes")["m3"].sum().reset_index().sort_values("mes")
    tot["Mes"]=tot["mes"].apply(lambda x:MES[x-1])
    fig=go.Figure()
    fig.add_trace(go.Bar(x=tot["Mes"],y=tot["m3"],marker_color="#00aaff",opacity=.7,name="Total m³"))
    fig.add_trace(go.Scatter(x=tot["Mes"],y=tot["m3"].cumsum(),mode="lines+markers",
        line=dict(color="#00c853",width=3),marker=dict(size=7),name="Acumulat"))
    fig.update_layout(paper_bgcolor="white",plot_bgcolor="#f8fafc",font=dict(color="#1a202c"),height=320,
        xaxis=dict(gridcolor="#e2e8f0"),yaxis=dict(gridcolor="#e2e8f0",title="m³"),
        legend=dict(bgcolor="white",bordercolor="#e2e8f0",borderwidth=1),
        margin=dict(l=40,r=10,t=10,b=40))
    return fig

# ── BUSCADOR VECINOS ──────────────────────────────────────────────────────────
def buscar_vecino(vdf, key_suffix=""):
    query = st.text_input(T("search_neighbor"), key="search_"+key_suffix)
    if query:
        mask = vdf["nombre"].str.lower().str.contains(query.lower(), na=False)
        vdf_f = vdf[mask]
    else:
        vdf_f = vdf
    return vdf_f

# ── INIT ──────────────────────────────────────────────────────────────────────
init_db()
if "lang" not in st.session_state: st.session_state["lang"]="es"
if "role" not in st.session_state:
    # LOGIN
    col1,col2,col3=st.columns([1,2,1])
    with col2:
        st.markdown(f"""<div style="text-align:center;padding:2rem 0 1.5rem 0;">
            <div class="logo-title">💧 LES LLOSES</div>
            <div class="logo-sub">Gestió Municipal d'Aigues · Booster MT</div></div>""",unsafe_allow_html=True)
        lang_opt=st.radio("🌐 Idioma / Llengua",["Castellano","Català"],horizontal=True,key="lang_login")
        st.session_state["lang"]="ca" if lang_opt=="Català" else "es"
        st.markdown(f"<h3 style='color:{C_BLUE};margin-top:.5rem;'>{T('login_title')}</h3>",unsafe_allow_html=True)
        with st.form("lf"):
            u=st.text_input(T("login_user")); p=st.text_input(T("login_pass"),type="password")
            if st.form_submit_button(T("login_btn"),use_container_width=True):
                r=check_login(u,p)
                if r:
                    st.session_state["user_id"]=r[0]; st.session_state["role"]=r[1]
                    st.session_state["vecino_id"]=r[2]; st.session_state["username"]=u; st.rerun()
                else: st.error(T("login_err"))
        st.markdown(f"""<div class="card" style="margin-top:1rem;">
            <small><b>Demo:</b> admin / admin123 &nbsp;|&nbsp; vecino: joan.puig / vecino123</small></div>""",
            unsafe_allow_html=True)
    st.stop()

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""<div class="logo-title" style="padding:.5rem 0 .2rem 0;">💧 LES LLOSES</div>
        <div class="logo-sub">Booster MT · Aigues</div><hr style="border-color:{C_BORD};margin:.8rem 0;">""",
        unsafe_allow_html=True)
    lang_opt=st.radio("🌐",["Castellano","Català"],horizontal=True,
        index=0 if st.session_state["lang"]=="es" else 1,key="lang_sw")
    st.session_state["lang"]="ca" if lang_opt=="Català" else "es"
    role=st.session_state["role"]
    if role=="admin":
        menu=st.radio("",[ T("menu_consums"),T("menu_veins"),T("menu_fact"),T("menu_cfg")])
    else:
        menu=st.radio("",[T("menu_mycons"),T("menu_myfact")])
    st.markdown(f"<hr style='border-color:{C_BORD};'>",unsafe_allow_html=True)
    badge=f"badge-admin" if role=="admin" else "badge-vecino"
    st.markdown(f"<span class='{badge}'>{T('role_'+role)}</span> <small style='color:{C_GRAY};'> {st.session_state['username']}</small>",unsafe_allow_html=True)
    st.markdown("<br>",unsafe_allow_html=True)
    if st.button(T("logout"),use_container_width=True):
        for k in ["role","user_id","vecino_id","username"]: st.session_state.pop(k,None)
        st.rerun()

role=st.session_state["role"]

# ══ ADMIN: CONSUMOS ════════════════════════════════════════════════════════════
if role=="admin" and menu==T("menu_consums"):
    st.title(T("menu_consums"))
    con=dbcon()
    anyos=pd.read_sql("SELECT DISTINCT anyo FROM consumos ORDER BY anyo DESC",con)["anyo"].tolist()
    vdf=pd.read_sql("SELECT * FROM vecinos",con); con.close()
    c1,c2=st.columns([1,1])
    anyo=c1.selectbox(T("year"),anyos or [2025])
    vista=c2.radio("",[ T("view_per_neighbor"),T("view_accumulated")],horizontal=True)
    con=dbcon()
    df=pd.read_sql("SELECT v.nombre,c.mes,c.m3 FROM consumos c JOIN vecinos v ON c.vecino_id=v.id WHERE c.anyo={} ORDER BY v.nombre,c.mes".format(anyo),con)
    con.close()
    MES=months()
    if df.empty: st.info(T("no_data"))
    elif vista==T("view_per_neighbor"):
        st.subheader(T("view_per_neighbor"))
        vdf_f=buscar_vecino(vdf,"consums")
        vecinos_lista=vdf_f["nombre"].tolist() if not vdf_f.empty else vdf["nombre"].tolist()
        if vecinos_lista:
            vsel=st.selectbox(T("neighbor"),vecinos_lista,key="vsel_cons")
            mes_sel=st.selectbox(T("month"),list(range(1,13)),format_func=lambda x:MES[x-1],key="mes_sel_cons")
            df_v=df[df["nombre"]==vsel]
            if not df_v.empty:
                df_v_m=df_v[df_v["mes"]==mes_sel]
                k1,k2,k3=st.columns(3)
                total_mes_sel = float(df_v_m["m3"].sum()) if not df_v_m.empty else 0.0
                k1.metric("Total {}".format(anyo),"{:.1f} m³".format(df_v["m3"].sum()))
                k2.metric("Mes seleccionat",MES[mes_sel-1])
                k3.metric("Consum del mes","{:.1f} m³".format(total_mes_sel))
                st.subheader("Evolució anual – "+vsel)
                st.plotly_chart(chart_line(df_v.copy(),vsel,st.session_state["lang"]),use_container_width=True)
                if not df_v_m.empty:
                    st.caption("Mes seleccionat: {} · Consum: {:.1f} m³".format(MES[mes_sel-1], total_mes_sel))
                else:
                    st.info(T("no_data"))
        st.subheader(T("bar_chart"))
        mes_bar=st.selectbox(T("month"),list(range(1,13)),format_func=lambda x:MES[x-1],key="mes_bar")
        df_mes=df[df["mes"]==mes_bar].sort_values("m3",ascending=False)
        if not df_mes.empty: st.plotly_chart(chart_bar(df_mes,st.session_state["lang"]),use_container_width=True)
        # Tabla resumen
        pivot=df.pivot_table(index="nombre",columns="mes",values="m3",aggfunc="sum")
        pivot.columns=[MES[c-1] for c in pivot.columns]
        pivot["TOTAL"]=pivot.sum(axis=1)
        st.dataframe(pivot.round(2),use_container_width=True)
    else:
        st.subheader(T("view_accumulated"))
        st.plotly_chart(chart_acumulat(df.copy(),st.session_state["lang"]),use_container_width=True)
        tot=df.groupby("mes")["m3"].sum().reset_index().sort_values("mes")
        tot["Mes"]=tot["mes"].apply(lambda x:MES[x-1])
        k1,k2,k3=st.columns(3)
        k1.metric("Total anual","{:.1f} m³".format(tot["m3"].sum()))
        k2.metric("Mes màxim",MES[tot.loc[tot["m3"].idxmax(),"mes"]-1])
        k3.metric("Mitjana","{:.1f} m³".format(tot["m3"].mean()))
        tot["Acumulat m³"]=tot["m3"].cumsum().round(2)
        st.dataframe(tot[["Mes","m3","Acumulat m³"]].rename(columns={"m3":"m³"}),use_container_width=True,hide_index=True)

# ══ ADMIN: VECINOS ═════════════════════════════════════════════════════════════
elif role=="admin" and menu==T("menu_veins"):
    st.title(T("menu_veins"))
    con=dbcon(); vdf=pd.read_sql("SELECT * FROM vecinos",con); con.close()
    t1,t2,t3,t4=st.tabs([T("list"),T("add_neighbor"),T("register_reading"),"👤 Usuaris"])
    with t1:
        vdf_f=buscar_vecino(vdf,"veins_list")
        d=vdf_f.copy(); d["Contacte"]=d["tiene_email"].apply(lambda x:"✅ Email" if x else "✉️ Postal")
        st.dataframe(d[["id","nombre","direccion","email","Contacte"]].rename(
            columns={"id":"ID","nombre":T("name"),"direccion":T("address"),"email":T("email")}),
            use_container_width=True,hide_index=True)
    with t2:
        with st.form("fv"):
            n=st.text_input(T("name")); a=st.text_input(T("address")); e=st.text_input(T("email"))
            if st.form_submit_button(T("add")) and n:
                con=dbcon(); con.execute("INSERT INTO vecinos (nombre,direccion,email,tiene_email) VALUES (?,?,?,?)",(n,a,e,1 if e else 0))
                con.commit(); con.close(); st.success(T("saved_ok")); st.rerun()
    with t3:
        with st.form("fc"):
            vdf2=pd.read_sql("SELECT * FROM vecinos",dbcon())
            vdf2_f=vdf2  # search within form not possible easily
            vs=st.selectbox(T("neighbor"),vdf2["nombre"].tolist())
            ay=st.number_input(T("year"),min_value=2020,max_value=2035,value=date.today().year)
            ms=st.selectbox(T("month"),list(range(1,13)),format_func=lambda x:months()[x-1])
            v3=st.number_input("m³",min_value=0.0,step=0.1)
            if st.form_submit_button(T("save")):
                vid=vdf2[vdf2["nombre"]==vs]["id"].values[0]
                con=dbcon()
                ex=con.execute("SELECT id FROM consumos WHERE vecino_id=? AND anyo=? AND mes=? AND fuente!=?",(int(vid),int(ay),int(ms),"sensor")).fetchone()
                if ex: con.execute("UPDATE consumos SET m3=? WHERE id=?",(v3,ex[0]))
                else: con.execute("INSERT INTO consumos (vecino_id,anyo,mes,m3,fuente) VALUES (?,?,?,?,?)",(int(vid),int(ay),int(ms),v3,"manual"))
                con.commit(); con.close(); st.success(T("saved_ok"))
    with t4:
        con=dbcon(); udf=pd.read_sql("SELECT id,username,role,vecino_id FROM users",con); con.close()
        st.dataframe(udf,use_container_width=True,hide_index=True)
        st.markdown("---"); st.subheader("Canviar contrasenya")
        with st.form("fpw"):
            usel=st.selectbox("Usuari",udf["username"].tolist())
            newpw=st.text_input("Nova contrasenya",type="password")
            if st.form_submit_button(T("save")) and newpw:
                con=dbcon(); con.execute("UPDATE users SET password=? WHERE username=?",(hash_pw(newpw),usel))
                con.commit(); con.close(); st.success(T("saved_ok"))

# ══ ADMIN: FACTURACIÓN ═════════════════════════════════════════════════════════
elif role=="admin" and menu==T("menu_fact"):
    st.title(T("menu_fact"))
    con=dbcon()
    vdf=pd.read_sql("SELECT * FROM vecinos",con)
    tar=pd.read_sql("SELECT * FROM tarifas WHERE id=1",con).iloc[0]
    anyos=pd.read_sql("SELECT DISTINCT anyo FROM consumos ORDER BY anyo DESC",con)["anyo"].tolist()
    con.close()
    c1,c2=st.columns(2)
    af=c1.selectbox(T("year"),anyos or [2025])
    mf=c2.selectbox(T("month"),list(range(1,13)),format_func=lambda x:months()[x-1],index=date.today().month-1)
    st.markdown("---")
    # Buscador
    vdf_f=buscar_vecino(vdf,"fact")
    st.subheader("{} {} {}".format(T("invoice_period"),months()[mf-1],af))
    con=dbcon()
    df_f=pd.read_sql("SELECT v.id,v.nombre,v.email,v.tiene_email,v.direccion,c.m3 FROM vecinos v LEFT JOIN consumos c ON c.vecino_id=v.id AND c.anyo={} AND c.mes={}".format(af,mf),con)
    con.close()
    # Filtrar por búsqueda
    if not vdf_f.empty and len(vdf_f)<len(vdf):
        df_f=df_f[df_f["nombre"].isin(vdf_f["nombre"])]
    total_mes=0
    for _,row in df_f.iterrows():
        m3v=float(row["m3"]) if row["m3"] else 0
        buf,nf,total,fname=make_pdf(row.to_dict(),mf,af,m3v,float(tar["precio_m3"]),float(tar["cuota_fija"]),float(tar["iva"]),st.session_state["lang"])
        total_mes+=total
        ico="📧" if row["tiene_email"] else "✉️"
        with st.expander("{} {}  ·  {:.2f} m³  ·  {:.2f} EUR".format(ico,row["nombre"],m3v,total)):
            ca,cb,cc=st.columns(3)
            ca.download_button(T("download_pdf"),data=buf.read(),file_name=fname,mime="application/pdf",key="d{}".format(row["id"]))
            if row["tiene_email"] and row["email"]: cb.info("📧 {}".format(row["email"]))
            else: cb.warning(T("no_email"))
            cc.metric(T("total"),"{:.2f} EUR".format(total))
    st.success("{}: **{:.2f} EUR**".format(T("total_billed"),total_mes))
    st.markdown("---")
    with st.expander(T("smtp_cfg")):
        sh=st.text_input(T("smtp_host"),"smtp.gmail.com")
        sp=st.number_input(T("smtp_port"),value=587)
        su=st.text_input(T("smtp_user"))
        spw=st.text_input(T("smtp_pass"),type="password")
    if st.button(T("send_all")):
        if not su or not spw: st.error("Configura el SMTP primer.")
        else:
            cfg={"host":sh,"port":sp,"user":su,"password":spw}
            prog=st.progress(0); ok_n=0; errs=[]
            amb=[r for _,r in df_f.iterrows() if r["tiene_email"]]
            for i,row in enumerate(amb):
                m3v=float(row["m3"]) if row["m3"] else 0
                buf2,nf2,_,_=make_pdf(row.to_dict(),mf,af,m3v,float(tar["precio_m3"]),float(tar["cuota_fija"]),float(tar["iva"]),st.session_state["lang"])
                ok,err=send_email_fn(row["email"],row["nombre"],nf2,mf,af,buf2,cfg,st.session_state["lang"])
                if ok: ok_n+=1
                else: errs.append("{}: {}".format(row["nombre"],err))
                prog.progress((i+1)/len(amb))
            st.success("{} {}".format(ok_n,T("sent_ok")))
            for e in errs: st.error(e)

# ══ ADMIN: CONFIGURACION ═══════════════════════════════════════════════════════
elif role=="admin" and menu==T("menu_cfg"):
    st.title(T("menu_cfg"))
    con=dbcon(); tar=pd.read_sql("SELECT * FROM tarifas WHERE id=1",con).iloc[0]; con.close()
    st.subheader(T("tariff"))
    with st.form("ft"):
        p=st.number_input(T("tariff"),value=float(tar["precio_m3"]),step=0.0001,format="%.4f")
        q=st.number_input(T("fixed_fee"),value=float(tar["cuota_fija"]),step=0.5,format="%.2f")
        iv=st.number_input(T("vat"),value=float(tar["iva"])*100,step=1.0,format="%.0f")
        if st.form_submit_button(T("save")):
            con=dbcon(); con.execute("UPDATE tarifas SET precio_m3=?,cuota_fija=?,iva=? WHERE id=1",(p,q,iv/100))
            con.commit(); con.close(); st.success(T("saved_ok"))
    st.markdown("---"); st.subheader(T("new_year"))
    with st.form("fa"):
        na=st.number_input(T("year"),min_value=2020,max_value=2035,value=date.today().year+1)
        if st.form_submit_button(T("save")):
            con=dbcon(); vids=pd.read_sql("SELECT id FROM vecinos",con)
            for _,v in vids.iterrows():
                for mm in range(1,13):
                    ex=con.execute("SELECT id FROM consumos WHERE vecino_id=? AND anyo=? AND mes=?",(v["id"],int(na),mm)).fetchone()
                    if not ex: con.execute("INSERT INTO consumos (vecino_id,anyo,mes,m3,fuente) VALUES (?,?,?,?,?)",(v["id"],int(na),mm,0,"manual"))
            con.commit(); con.close(); st.success("{} {}".format(na,T("saved_ok")))
    st.markdown("---"); st.subheader("👤 Canviar contrasenya d'usuari")
    con=dbcon(); udf=pd.read_sql("SELECT username,role FROM users",con); con.close()
    with st.form("fpw2"):
        usel=st.selectbox("Usuari",udf["username"].tolist())
        newpw=st.text_input("Nova contrasenya",type="password")
        if st.form_submit_button(T("save")) and newpw:
            con=dbcon(); con.execute("UPDATE users SET password=? WHERE username=?",(hash_pw(newpw),usel))
            con.commit(); con.close(); st.success(T("saved_ok"))

# ══ VECINO: MIS CONSUMOS ═══════════════════════════════════════════════════════
elif role=="vecino" and menu==T("menu_mycons"):
    vid=st.session_state["vecino_id"]
    con=dbcon()
    vinfo=con.execute("SELECT nombre FROM vecinos WHERE id=?",(vid,)).fetchone()
    anyos=pd.read_sql("SELECT DISTINCT anyo FROM consumos WHERE vecino_id={} ORDER BY anyo DESC".format(vid),con)["anyo"].tolist()
    con.close()
    vname=vinfo[0] if vinfo else ""
    st.title("👋 {}".format(vname)); st.subheader(T("menu_mycons"))
    anyo=st.selectbox(T("year"),anyos or [2025])
    con=dbcon(); df_v=pd.read_sql("SELECT mes,m3 FROM consumos WHERE vecino_id={} AND anyo={} ORDER BY mes".format(vid,anyo),con); con.close()
    MES=months()
    if df_v.empty: st.info(T("no_data"))
    else:
        k1,k2,k3=st.columns(3)
        k1.metric("Total {}".format(anyo),"{:.1f} m³".format(df_v["m3"].sum()))
        k2.metric("Mes màxim",MES[df_v.loc[df_v["m3"].idxmax(),"mes"]-1])
        k3.metric("Mitjana","{:.1f} m³/mes".format(df_v["m3"].mean()))
        st.plotly_chart(chart_line(df_v.copy(),vname,st.session_state["lang"]),use_container_width=True)
        df_v["Mes"]=df_v["mes"].apply(lambda x:MES[x-1])
        st.dataframe(df_v[["Mes","m3"]].rename(columns={"m3":"m³"}),use_container_width=True,hide_index=True)

# ══ VECINO: MIS FACTURAS ═══════════════════════════════════════════════════════
elif role=="vecino" and menu==T("menu_myfact"):
    vid=st.session_state["vecino_id"]
    con=dbcon()
    vinfo=con.execute("SELECT * FROM vecinos WHERE id=?",(vid,)).fetchone()
    tar=pd.read_sql("SELECT * FROM tarifas WHERE id=1",con).iloc[0]
    anyos=pd.read_sql("SELECT DISTINCT anyo FROM consumos WHERE vecino_id={} ORDER BY anyo DESC".format(vid),con)["anyo"].tolist()
    con.close()
    vrow={"id":vinfo[0],"nombre":vinfo[1],"direccion":vinfo[2],"email":vinfo[3]}
    st.title(T("menu_myfact"))
    anyo_f=st.selectbox(T("year"),anyos or [2025])
    con=dbcon(); cons=pd.read_sql("SELECT mes,m3 FROM consumos WHERE vecino_id={} AND anyo={} ORDER BY mes".format(vid,anyo_f),con); con.close()
    MES=months()
    for _,crow in cons.iterrows():
        m3v=float(crow["m3"]) if crow["m3"] else 0
        buf,nf,total,fname=make_pdf(vrow,int(crow["mes"]),anyo_f,m3v,float(tar["precio_m3"]),float(tar["cuota_fija"]),float(tar["iva"]),st.session_state["lang"])
        with st.expander("{} {} – {:.2f} EUR".format(MES[int(crow["mes"])-1],anyo_f,total)):
            st.download_button(T("download_pdf"),data=buf.read(),file_name=fname,mime="application/pdf",key="vf{}".format(crow["mes"]))
            st.metric(T("total"),"{:.2f} EUR".format(total))
