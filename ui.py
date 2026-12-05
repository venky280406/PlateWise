"""PlateWise look and feel: theme colours, CSS and small HTML components. No business logic lives here."""
import base64, html, os, re
from functools import lru_cache
import streamlit as st

# ---- Palette taken from the PlateWise logo (dull orange + olive green on cream) ----
ORANGE, ORANGE_D, ORANGE_S, ORANGE_L = "#BE744E", "#9C5A38", "#F3E1D5", "#DDA582"
OLIVE, OLIVE_D, OLIVE_S, OLIVE_L = "#5E6E2E", "#324C36", "#E6EAD0", "#9AA95A"
CREAM, PAPER, INK, MUTED, LINE = "#F7F5E9", "#FFFEF8", "#2B2B24", "#6F705E", "#E4E1CB"
VEG, NONVEG, SAND = OLIVE, "#A4452F", "#CDAE5A"
COLORWAY = [OLIVE, ORANGE, OLIVE_L, ORANGE_L, OLIVE_D, ORANGE_D]
HERE = os.path.dirname(os.path.abspath(__file__))

_FONTS = "@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&display=swap');"
_ROOT = (f":root{{--orange:{ORANGE};--orange-d:{ORANGE_D};--orange-s:{ORANGE_S};--olive:{OLIVE};--olive-d:{OLIVE_D};--olive-s:{OLIVE_S};"
         f"--cream:{CREAM};--paper:{PAPER};--ink:{INK};--muted:{MUTED};--line:{LINE};--veg:{VEG};--nonveg:{NONVEG};--sand:{SAND};"
         "--serif:'Fraunces',Georgia,'Times New Roman',serif;--sans:'DM Sans',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;}")

_CSS = """
html{scroll-behavior:smooth}
.stApp,.stApp p,.stApp label,.stApp li,.stApp input,.stApp textarea,.stApp button,.stApp [data-testid="stMarkdownContainer"],.stApp [data-baseweb="tab"]{font-family:var(--sans)}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:var(--serif);color:var(--olive-d);letter-spacing:-.01em}
.stApp{background:var(--cream);color:var(--ink)}
.block-container{max-width:1180px;padding:1.1rem 1.5rem 4rem}
[data-testid="stHeader"]{background:transparent}
#MainMenu,footer,[data-testid="stMainMenu"],[data-testid="stAppDeployButton"],.stDeployButton,[data-testid="stDecoration"]{display:none!important}
[data-stale="true"]{opacity:1!important}
@keyframes pwUp{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;scroll-behavior:auto!important}}

/* ---- header ---- */
.pw-top{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;padding:4px 2px 14px;margin-bottom:6px;border-bottom:1px solid var(--line)}
.pw-brand{display:flex;align-items:center;gap:14px}
.pw-brand img{width:62px;height:62px;object-fit:contain;flex:none}
.pw-word{font-family:var(--serif);font-weight:700;font-size:2.15rem;line-height:1;color:var(--olive-d);letter-spacing:-.02em}
.pw-word span{color:var(--orange)}
.pw-tag{color:var(--muted);font-size:.9rem;margin-top:5px}
.pw-chips{display:flex;gap:8px;flex-wrap:wrap}
.pw-chip{background:var(--paper);border:1px solid var(--line);border-radius:99px;padding:6px 13px;font-size:.84rem;font-weight:600;color:var(--ink);white-space:nowrap}
.pw-chip.orange{background:var(--orange-s);border-color:#E8CDBA;color:var(--orange-d)}
.pw-chip.olive{background:var(--olive-s);border-color:#D3D9B3;color:var(--olive-d)}
.pw-side{display:flex;align-items:center;gap:10px;margin:2px 0 14px}
.pw-side img{width:38px;height:38px;object-fit:contain}
.pw-side b{font-family:var(--serif);font-size:1.3rem;color:var(--olive-d)}.pw-side b span{color:var(--orange)}
.pw-lab{font-size:.74rem;letter-spacing:.09em;text-transform:uppercase;color:var(--muted);font-weight:700;margin:4px 0 2px}

/* ---- hero, kpi, notes ---- */
.pw-hero{position:relative;overflow:hidden;color:#fff;border-radius:22px;padding:24px 28px;margin:6px 0 14px;animation:pwUp .45s ease both;
  background:linear-gradient(135deg,var(--olive-d) 0%,var(--olive) 72%,#76863B 100%);box-shadow:0 14px 30px -16px rgba(50,76,54,.7)}
.pw-hero.orange{background:linear-gradient(135deg,var(--orange-d) 0%,var(--orange) 70%,#D08C66 100%);box-shadow:0 14px 30px -16px rgba(156,90,56,.7)}
.pw-hero:after{content:"";position:absolute;right:-70px;top:-80px;width:250px;height:250px;border-radius:50%;background:radial-gradient(circle,rgba(247,245,233,.20),transparent 68%)}
.pw-hero .k{font-size:.78rem;letter-spacing:.1em;text-transform:uppercase;opacity:.85;font-weight:600}
.pw-hero .t{font-family:var(--serif);font-weight:700;font-size:2.3rem;line-height:1.1;margin:6px 0 8px}
.pw-hero .s{font-size:1rem;opacity:.95;line-height:1.6}
.pw-hero .mark{border-color:#fff;color:#fff!important;background:rgba(255,255,255,.12)}
.pw-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin:12px 0}
.pw-kpi{position:relative;background:var(--paper);border:1px solid var(--line);border-radius:18px;padding:16px 18px 15px;animation:pwUp .45s ease both;transition:transform .2s ease,box-shadow .2s ease}
.pw-kpi:before{content:"";position:absolute;left:18px;top:0;width:34px;height:4px;border-radius:0 0 4px 4px;background:var(--orange)}
.pw-kpi.olive:before{background:var(--olive)}.pw-kpi.ink:before{background:var(--olive-d)}
.pw-kpi:hover{transform:translateY(-3px);box-shadow:0 14px 26px -16px rgba(50,76,54,.55)}
.pw-kpi .l{font-size:.74rem;letter-spacing:.07em;text-transform:uppercase;color:var(--muted);font-weight:700;margin-top:4px}
.pw-kpi .v{font-family:var(--serif);font-size:1.8rem;font-weight:700;line-height:1.15;margin-top:5px;color:var(--orange-d);overflow-wrap:anywhere}
.pw-kpi.olive .v{color:var(--olive)}.pw-kpi.ink .v{color:var(--olive-d)}
.pw-kpi .s{font-size:.82rem;color:var(--muted);margin-top:3px}
.pw-note{background:var(--paper);border:1px solid var(--line);border-left:5px solid var(--orange);border-radius:14px;padding:12px 16px;margin:10px 0;font-size:.95rem;line-height:1.55}
.pw-note.olive{border-left-color:var(--olive);background:#FAFAEE}
.pw-brief{background:var(--paper);border:1px solid var(--line);border-left:6px solid var(--orange);border-radius:18px;padding:16px 22px;margin:10px 0 10px;animation:pwUp .45s ease both}
.pw-brief h3{margin:0 0 6px;font-size:1.25rem}.pw-brief p{margin:6px 0;font-size:.97rem;line-height:1.55}.pw-brief .hd{font-size:1.1rem;font-weight:700}
.pw-sec{margin:14px 0 8px}.pw-sec h3{margin:0;font-size:1.3rem;display:flex;align-items:center}.pw-sec p{margin:3px 0 0;color:var(--muted);font-size:.9rem}

/* ---- lists, pills, marks ---- */
.pw-list{display:grid;gap:9px}
.pw-item{display:flex;justify-content:space-between;align-items:center;gap:14px;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:11px 15px;
  animation:pwUp .4s ease both;transition:transform .18s ease,box-shadow .18s ease,border-color .18s ease}
.pw-item:hover{transform:translateX(3px);border-color:#CFCB9E;box-shadow:0 8px 18px -14px rgba(50,76,54,.6)}
.pw-item .nm{font-weight:600;line-height:1.3}.pw-item small{display:block;color:var(--muted);font-size:.8rem;margin-top:2px;line-height:1.4}
.pw-item .q{font-family:var(--serif);font-size:1.55rem;font-weight:700;white-space:nowrap}
.pw-item.veg{border-left:5px solid var(--veg)}.pw-item.veg .q{color:var(--veg)}
.pw-item.nv{border-left:5px solid var(--nonveg)}.pw-item.nv .q{color:var(--nonveg)}
.mark{display:inline-block;flex:none;width:15px;height:15px;border:1.8px solid currentColor;border-radius:3px;position:relative;vertical-align:-2px;margin-right:8px}
.mark:after{content:"";position:absolute;inset:2.6px;border-radius:50%;background:currentColor}
.mark.veg{color:var(--veg)}.mark.nv{color:var(--nonveg)}
.pw-pills{margin:4px 0 2px}
.pw-pill{display:inline-block;background:var(--orange-s);color:var(--orange-d);padding:5px 13px;border-radius:99px;font-size:.86rem;margin:3px 6px 3px 0;font-weight:500}
.pw-pill.olive{background:var(--olive-s);color:var(--olive-d)}
.pw-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:8px 0 12px}
.pw-step{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:10px 14px;font-size:.88rem;display:flex;gap:10px;align-items:center}
.pw-step .n{flex:none;width:26px;height:26px;border-radius:50%;background:var(--orange);color:#fff;display:grid;place-items:center;font-size:.85rem;font-weight:700}
.pw-week{display:grid;grid-template-columns:repeat(auto-fit,minmax(86px,1fr));gap:10px;margin:6px 0 12px}
.pw-day{background:var(--paper);border:1px solid var(--line);border-radius:16px;padding:12px 6px;text-align:center;animation:pwUp .45s ease both;transition:transform .18s ease}
.pw-day:hover{transform:translateY(-3px)}.pw-day small{color:var(--muted)}
.pw-day .dot{display:block;width:16px;height:16px;border-radius:50%;margin:9px auto 6px}
.pw-foot{text-align:center;color:var(--muted);font-size:.8rem;margin-top:26px;padding-top:14px;border-top:1px solid var(--line)}

/* ---- tabs: main tabs underline, nested tabs become pills ---- */
.stTabs [data-baseweb="tab-list"]{gap:2px;overflow-x:auto;flex-wrap:nowrap;scrollbar-width:none;border-bottom:1px solid var(--line)}
.stTabs [data-baseweb="tab-list"]::-webkit-scrollbar{display:none}
.stTabs [data-baseweb="tab"]{height:auto;padding:11px 17px;font-weight:600;color:var(--muted);white-space:nowrap;border-radius:12px 12px 0 0;transition:color .2s,background .2s}
.stTabs [data-baseweb="tab"]:hover{color:var(--orange-d);background:rgba(190,116,78,.09)}
.stTabs [data-baseweb="tab"][aria-selected="true"]{color:var(--orange-d)}
.stTabs [data-baseweb="tab-highlight"]{background:var(--orange);height:3px;border-radius:3px;transition:all .25s ease}
.stTabs [data-baseweb="tab-border"]{display:none}
.stTabs .stTabs [data-baseweb="tab-list"]{border:none;background:rgba(94,110,46,.10);padding:4px;border-radius:14px;width:fit-content;max-width:100%;margin:6px 0 4px}
.stTabs .stTabs [data-baseweb="tab"]{padding:7px 15px;border-radius:10px;color:var(--olive-d)}
.stTabs .stTabs [data-baseweb="tab"][aria-selected="true"]{background:var(--paper);box-shadow:0 1px 6px rgba(50,76,54,.18);color:var(--olive-d)}
.stTabs .stTabs [data-baseweb="tab-highlight"]{display:none}

/* ---- sidebar, buttons, inputs ---- */
[data-testid="stSidebar"]{background:#FBFAEF;border-right:1px solid var(--line)}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:1rem}
div.stButton>button,.stDownloadButton>button,.stLinkButton a,[data-testid="stFormSubmitButton"]>button{border-radius:12px;font-weight:600;border:1.5px solid var(--orange);color:var(--orange-d);background:var(--paper);transition:all .18s ease}
div.stButton>button:hover,.stDownloadButton>button:hover,.stLinkButton a:hover,[data-testid="stFormSubmitButton"]>button:hover{background:var(--orange);color:#fff;border-color:var(--orange);transform:translateY(-1px);box-shadow:0 8px 16px -10px rgba(156,90,56,.9)}
[data-testid="stForm"],[data-testid="stExpander"],[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px}
[data-testid="stExpander"]{background:var(--paper);border-color:var(--line)}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden}
[data-baseweb="select"]>div,[data-baseweb="input"]>div,[data-baseweb="base-input"]{border-radius:12px}

@media (max-width:760px){
 .block-container{padding:.7rem .8rem 3rem}
 .pw-brand img{width:50px;height:50px}.pw-word{font-size:1.75rem}
 .pw-hero{padding:18px 18px;border-radius:18px}.pw-hero .t{font-size:1.65rem}
 .pw-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
 .pw-kpi{padding:13px 13px 12px}.pw-kpi .v{font-size:1.4rem}
 .pw-item .q{font-size:1.3rem}
 .stTabs [data-baseweb="tab"]{padding:10px 12px;font-size:.92rem}
 .stTabs .stTabs [data-baseweb="tab"]{padding:6px 11px}
 .pw-week{grid-template-columns:repeat(4,minmax(0,1fr))}
}
"""

def _minify(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)                 # drop comments
    return re.sub(r"\s+", " ", css).replace("{ ", "{").replace("; }", ";}").strip()

def inject_css():
    st.markdown("<style>" + _FONTS + _ROOT + _minify(_CSS) + "</style>", unsafe_allow_html=True)

# ---------------- helpers ----------------
def esc(s): return html.escape(str(s))
def _h(s): return "".join(line.strip() for line in s.splitlines())          # no newlines or indents, so markdown never turns HTML into a code block

@lru_cache(maxsize=1)
def _logo64():
    with open(os.path.join(HERE, "assets", "logo_header.png"), "rb") as f: return base64.b64encode(f.read()).decode()

def mark(diet): return f'<span class="mark {"veg" if diet == "Veg" else "nv"}"></span>'
def chip(text, tone=""): return f'<span class="pw-chip {tone}">{text}</span>'
def pills(items, tone=""): return '<div class="pw-pills">' + "".join(f'<span class="pw-pill {tone}">{p}</span>' for p in items) + "</div>"

def header(chips_html):
    return _h(f'<div class="pw-top"><div class="pw-brand"><img src="data:image/png;base64,{_logo64()}" alt="PlateWise logo">'
              f'<div><div class="pw-word">Plate<span>Wise</span></div><div class="pw-tag">Cook right. Buy right. Waste less.</div></div></div>'
              f'<div class="pw-chips">{chips_html}</div></div>')

def side_brand(): return _h(f'<div class="pw-side"><img src="data:image/png;base64,{_logo64()}" alt=""><b>Plate<span>Wise</span></b></div>')
def label(text): return f'<div class="pw-lab">{text}</div>'
def section(title, sub=""): return _h(f'<div class="pw-sec"><h3>{title}</h3>' + (f"<p>{sub}</p>" if sub else "") + "</div>")
def hero(kicker, title, sub="", tone=""): return _h(f'<div class="pw-hero {tone}"><div class="k">{kicker}</div><div class="t">{title}</div><div class="s">{sub}</div></div>')
def kpi(lbl, value, sub="", tone="orange"):
    return _h(f'<div class="pw-kpi {tone}"><div class="l">{lbl}</div><div class="v">{value}</div>' + (f'<div class="s">{sub}</div>' if sub else "") + "</div>")
def grid(*cards): return '<div class="pw-grid">' + "".join(cards) + "</div>"
def note(text, tone=""): return f'<div class="pw-note {tone}">{text}</div>'
def item_row(name, sub, qty, diet):
    return _h(f'<div class="pw-item {"veg" if diet == "Veg" else "nv"}"><div><div class="nm">{name}</div><small>{sub}</small></div><div class="q">{qty}</div></div>')
def item_list(rows): return '<div class="pw-list">' + "".join(rows) + "</div>"
def steps(texts): return '<div class="pw-steps">' + "".join(f"<div class='pw-step'><span class='n'>{i}</span><span>{t}</span></div>" for i, t in enumerate(texts, 1)) + "</div>"
def day_card(wd, dt, color, text, text_color=None):
    return _h(f'<div class="pw-day"><b>{wd}</b><br><small>{dt}</small><span class="dot" style="background:{color}"></span><b style="color:{text_color or color}">{text}</b></div>')
def week(cards): return '<div class="pw-week">' + "".join(cards) + "</div>"
def footer(text): return f'<div class="pw-foot">{text}</div>'

# ---------------- charts ----------------
def style(fig, h=320, title=None, **k):
    layout = dict(height=h, margin=dict(l=8, r=8, t=52 if title else 18, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                  font=dict(family="DM Sans, system-ui, sans-serif", color=INK, size=13), colorway=COLORWAY,
                  legend=dict(orientation="h", y=1.02, yanchor="bottom", x=1, xanchor="right"),
                  hoverlabel=dict(bgcolor=PAPER, bordercolor=LINE, font=dict(color=INK)))
    if title: layout["title"] = dict(text=title, x=0, xanchor="left", font=dict(family="Fraunces, Georgia, serif", size=17, color=OLIVE_D))
    layout.update(k); fig.update_layout(**layout)
    fig.update_xaxes(showgrid=False, linecolor=LINE, tickfont=dict(color=MUTED)); fig.update_yaxes(gridcolor=LINE, zeroline=False, tickfont=dict(color=MUTED))
    return fig

def show(fig): st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
