# app.py — Login + Menu (Simulatore / Budget / Storico+Target) con Google Sheets
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from dateutil.relativedelta import relativedelta

# --- Google Sheets ---
import gspread
from google.oauth2.service_account import Credentials
from gspread_dataframe import set_with_dataframe, get_as_dataframe

# ================== CONFIG UI ==================
st.set_page_config(
    page_title="BudgetGentile",
    page_icon="💶",
    layout="wide",
    initial_sidebar_state="expanded",
)

BRAND = {
    "primary": "#0ea5a6",
    "accent":  "#475569",
    "ok":      "#16a34a",
    "danger":  "#ef4444",
    "bg":      "#ffffff",
    "bg2":     "#f6fafb",
    "text":    "#0f172a",
}
COLOR_ES  = ["#059669", "#ef4444"]
COLOR_ESM = ["#059669", "#ef4444", BRAND["primary"]]

SKULL_PIGGY_SVG = f"""
<svg width="32" height="32" viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
<defs><linearGradient id="g1" x1="0" y1="0" x2="0" y2="64">
<stop offset="0%" stop-color="{BRAND['primary']}" stop-opacity="0.9"/>
<stop offset="100%" stop-color="{BRAND['primary']}" stop-opacity="0.7"/>
</linearGradient></defs>
<rect x="8" y="10" width="48" height="40" rx="20" fill="url(#g1)" />
<rect x="24" y="14" width="16" height="3" rx="1.5" fill="#0b7c7d"/>
<circle cx="24.5" cy="28" r="2.8" fill="#0f172a"/>
<circle cx="39.5" cy="28" r="2.8" fill="#0f172a"/>
<path d="M28 34c0 2 2 3 4 3s4-1 4-3" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<path d="M20 34c3 2 7 2 12 0" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<path d="M32 34c5 2 9 2 12 0" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<rect x="18" y="48" width="8" height="4" rx="2" fill="#0b7c7d"/>
<rect x="38" y="48" width="8" height="4" rx="2" fill="#0b7c7d"/>
</svg>
"""

st.markdown(f"""
<style>
html, body, [data-testid="stAppViewContainer"] {{
  background: {BRAND["bg2"]};
  color: {BRAND["text"]};
  font-family: Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
}}
.card {{
  background: {BRAND["bg"]};
  border: 1px solid rgba(2,6,23,0.06);
  border-radius: 16px;
  padding: 1rem 1rem;
  box-shadow: 0 1px 2px rgba(2,6,23,0.04), 0 4px 12px rgba(2,6,23,0.04);
  margin-bottom: 1rem;
}}
[data-testid="stMetric"] {{
  background: {BRAND["bg"]};
  border:1px solid rgba(2,6,23,0.06);
  border-radius:16px;
  padding:.6rem .8rem;
}}
.app-header {{ display:flex; align-items:center; gap:.6rem; margin:.25rem 0 1rem 0; }}
.app-title {{ font-weight:700; letter-spacing:.2px; color:{BRAND["text"]}; }}
@media (max-width: 640px) {{
  .block-container {{padding-top: .6rem; padding-bottom: 2rem; padding-left: .6rem; padding-right: .6rem;}}
  h1 {{font-size: 1.3rem;}}
  h2 {{font-size: 1.1rem;}}
}}
</style>
""", unsafe_allow_html=True)

def card_start(): st.markdown('<div class="card">', unsafe_allow_html=True)
def card_end():   st.markdown('</div>', unsafe_allow_html=True)

def brand_fig(fig):
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=10,r=10,t=48,b=10),
        font=dict(family="Inter, system-ui, sans-serif", size=13, color=BRAND["text"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.2),
        title_x=0.02,
        title_font=dict(size=16, color=BRAND["text"]),
    )
    return fig

def ui_height(desktop=520, mobile=360):
    return mobile if st.session_state.get("is_mobile", False) else desktop

def mobile_cols(n: int):
    if st.session_state.get("is_mobile", False):
        parent = st.container()
        return [parent.container() for _ in range(n)]
    else:
        return st.columns(n)

# ================== LOGIN ==================
USERS = {
    "admin": "password123",
    "giovanni": "mypass2025",
}
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None

def login_view():
    st.markdown(f'<div class="app-header">{SKULL_PIGGY_SVG}<div class="app-title">🔐 BudgetGentile — Login</div></div>', unsafe_allow_html=True)
    user = st.text_input("👤 Utente")
    pwd  = st.text_input("🔑 Password", type="password")
    col1, col2 = st.columns([1,1])
    with col1:
        if st.button("Accedi", use_container_width=True):
            if user in USERS and USERS[user] == pwd:
                st.session_state.logged_in = True
                st.session_state.username = user
                st.rerun()
            else:
                st.error("Credenziali non valide")
    with col2:
        st.info("Utenti demo: **admin/password123** o **giovanni/mypass2025**")

# ================== GOOGLE SHEETS CLIENT ==================
SCOPE = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

@st.cache_resource(show_spinner=False)
def get_gsheets_client():
    creds_info = st.secrets["gcp_service_account"]
    creds = Credentials.from_service_account_info(creds_info, scopes=SCOPE)
    return gspread.authorize(creds)

@st.cache_resource(show_spinner=False)
def open_sheet():
    gc = get_gsheets_client()
    url = st.secrets["sheet_url"]
    return gc.open_by_url(url)

def _ensure_ws(sh, title):
    try:
        return sh.worksheet(title)
    except gspread.WorksheetNotFound:
        return sh.add_worksheet(title=title, rows=1000, cols=26)

def load_df(sh, title, dtypes: dict | None = None):
    ws = _ensure_ws(sh, title)
    df = get_as_dataframe(ws, evaluate_formulas=True, header=0)
    df = df.dropna(how="all")
    if dtypes and not df.empty:
        for col, typ in dtypes.items():
            if col in df.columns:
                try:
                    if typ == "float": df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
                    elif typ == "int": df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")
                    elif typ == "date": df[col] = pd.to_datetime(df[col], errors="coerce")
                    else: df[col] = df[col].astype(str)
                except Exception:
                    pass
    return df

def save_df(sh, title, df: pd.DataFrame):
    ws = _ensure_ws(sh, title)
    ws.clear()
    set_with_dataframe(ws, df.fillna(""), include_index=False, include_column_header=True)

# ================== FINANZA UTILS ==================
def monthly_rate(r_annual: float) -> float:
    return (1 + r_annual) ** (1/12) - 1

def simulate_growth(pv: float, pmt_monthly: float, r_annual: float, years: int,
                    inflation_annual: float = 0.0, tax_capgain: float = 0.0):
    rm = monthly_rate(r_annual)
    months_total = years * 12
    values_monthly = []
    value = pv
    for _ in range(1, months_total + 1):
        value = value * (1 + rm) + pmt_monthly
        values_monthly.append(value)

    rows = []
    for year in range(0, years + 1):
        if year == 0:
            val_anno = pv
            versati = pv
        else:
            val_anno = values_monthly[year * 12 - 1]
            versati = pv + pmt_monthly * (year * 12)

        gain = max(val_anno - versati, 0.0)
        tax_due = gain * tax_capgain
        val_netto = val_anno - tax_due
        real_factor = (1 + inflation_annual) ** year

        rows.append({
            "Anno": year,
            "Valore lordo (€)": val_anno,
            "Valore netto (€)": val_netto,
            "Capitale versato (€)": versati,
            "Tasse ipotetiche (€)": tax_due,
            "Valore reale lordo (€)": val_anno / real_factor,
            "Valore reale netto (€)": val_netto / real_factor,
            "Soglia 500k": val_anno >= 500_000,
            "Soglia 750k": val_anno >= 750_000,
            "Soglia 1M": val_anno >= 1_000_000,
        })

    df = pd.DataFrame(rows)
    has_1m = df["Soglia 1M"].any()
    idx_1m = df.index[df["Soglia 1M"]].min() if has_1m else None
    anno_1m = int(df.loc[idx_1m, "Anno"]) if idx_1m is not None else None
    return df, anno_1m

def required_monthly_pmt_for_goal(target_fv: float, pv: float, r_annual: float, years: int) -> float:
    rm = monthly_rate(r_annual)
    periods = years * 12
    growth = (1 + rm) ** periods
    denom = (growth - 1) / rm if rm != 0 else periods
    numer = target_fv - pv * growth
    return max(numer / denom, 0.0)

def monthly_from_row(row):
    amt = float(row["Importo"])
    return amt if str(row["Frequenza"]).lower().startswith("mens") else amt / 12.0

def expand_competenza(df_hist: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, r in df_hist.iterrows():
        data = pd.to_datetime(r["Data"])
        if pd.isna(data):
            continue
        n = int(r.get("Ripartizione (mesi)", 1) or 1); n = max(1, n)
        quota = float(r["Importo"]) / n
        for i in range(n):
            d_comp = (data + relativedelta(months=i)).replace(day=1)
            rows.append({
                "Data_comp": d_comp,
                "Anno": d_comp.year,
                "Mese": d_comp.month,
                "Anno-Mese": d_comp.to_period("M").astype(str),
                "Tipo": r["Tipo"],
                "Categoria": r["Categoria"],
                "Importo_effettivo": quota
            })
    return pd.DataFrame(rows)

# ================== SESSION & LOAD ==================
def ensure_session():
    if "is_mobile" not in st.session_state:
        st.session_state.is_mobile = False

    if "categories" not in st.session_state:
        st.session_state.categories = [
            "Affitto/Mutuo","Bollette","Spesa alimentare","Trasporti","Auto/Carburante",
            "Assicurazioni","Telefono/Internet","Salute/Farmaci","Istruzione/Corsi",
            "Ristoranti/Bar","Tempo libero","Viaggi/Vacanze","Sport/Fitness",
            "Abbigliamento","Regali/Donazioni","Altro","Stipendio","Altre entrate"
        ]
    if "budget_df" not in st.session_state:
        st.session_state.budget_df = pd.DataFrame([
            {"Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Affitto/Mutuo","Importo":800.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Bollette","Importo":200.0,"Frequenza":"Mensile"},
        ])
    if "storico_df" not in st.session_state:
        st.session_state.storico_df = pd.DataFrame([
            {"Data":"2025-09-01","Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Ripartizione (mesi)":1,"Note":""},
            {"Data":"2025-09-10","Tipo":"Spesa","Categoria":"Affitto/Mutuo","Importo":800.0,"Ripartizione (mesi)":1,"Note":"settembre"},
        ])
    st.session_state.storico_df["Data"] = pd.to_datetime(st.session_state.storico_df["Data"], errors="coerce")

    if "targets_df" not in st.session_state:
        st.session_state.targets_df = pd.DataFrame({
            "Categoria": sorted(set(st.session_state.categories)),
            "Target mensile (€)": [0.0]*len(set(st.session_state.categories))
        })

    # Carica da Google Sheets (se secrets presenti)
    try:
        sh = open_sheet()
        # Budget
        dfb = load_df(sh, "Budget", dtypes={"Importo":"float"})
        if not dfb.empty:
            keep = ["Tipo","Categoria","Importo","Frequenza"]
            st.session_state.budget_df = dfb[[c for c in keep if c in dfb.columns]].copy()
        # Storico
        dfh = load_df(sh, "Storico", dtypes={"Data":"date","Importo":"float","Ripartizione (mesi)":"int"})
        if not dfh.empty:
            keep = ["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Note"]
            st.session_state.storico_df = dfh[[c for c in keep if c in dfh.columns]].copy()
        # Target
        dft = load_df(sh, "Target", dtypes={"Target mensile (€)":"float"})
        if not dft.empty and "Categoria" in dft.columns:
            st.session_state.targets_df = dft[["Categoria","Target mensile (€)"]].copy()
    except Exception:
        st.sidebar.warning("⚠️ Google Sheets non configurato (o segreti mancanti).")

# ================== PAGINE ==================
def header():
    left, right = mobile_cols(2)
    with left:
        st.markdown(f'<div class="app-header">{SKULL_PIGGY_SVG}<div class="app-title">BudgetGentile</div></div>', unsafe_allow_html=True)
    with right:
        st.caption(f"Connesso come **{st.session_state.username}**")
        if st.button("🔓 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.username = None
            st.rerun()

def budget_page():
    header()
    card_start()
    st.subheader("✏️ Budget ricorrente")
    c1, c2 = mobile_cols(2)
    with c1:
        uploaded = st.file_uploader("Carica Budget (CSV)", type=["csv"], key="bud_csv")
        if uploaded:
            try:
                df_up = pd.read_csv(uploaded)
                keep = ["Tipo","Categoria","Importo","Frequenza"]
                if all(k in df_up.columns for k in keep):
                    st.session_state.budget_df = df_up[keep].copy()
                    st.success("Budget caricato.")
                else:
                    st.error("CSV non valido. Colonne richieste: Tipo, Categoria, Importo, Frequenza.")
            except Exception as e:
                st.error(f"Errore CSV: {e}")
    with c2:
        csv = st.session_state.budget_df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Scarica Budget (CSV)", csv, file_name="budget.csv", use_container_width=True)

    edited_budget = st.data_editor(
        st.session_state.budget_df,
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Tipo": st.column_config.SelectboxColumn("Tipo", options=["Entrata","Spesa"]),
            "Categoria": st.column_config.TextColumn("Categoria"),
            "Importo": st.column_config.NumberColumn("Importo", min_value=0.0, step=10.0),
            "Frequenza": st.column_config.SelectboxColumn("Frequenza", options=["Mensile","Annuale"]),
        }
    )
    st.session_state.budget_df = edited_budget

    if st.button("💾 Salva Budget su Cloud", use_container_width=True):
        try:
            sh = open_sheet()
            save_df(sh, "Budget", st.session_state.budget_df)
            st.success("✅ Budget salvato su Google Sheets.")
        except Exception as e:
            st.error(f"Errore salvataggio: {e}")

    # KPI & grafici
    dfb = st.session_state.budget_df.copy()
    if not dfb.empty:
        dfb["Mensilizzato (€)"] = dfb.apply(monthly_from_row, axis=1)
        entrate_m = dfb.loc[dfb["Tipo"]=="Entrata","Mensilizzato (€)"].sum()
        spese_m   = dfb.loc[dfb["Tipo"]=="Spesa","Mensilizzato (€)"].sum()
        cashflow  = entrate_m - spese_m
    else:
        entrate_m = spese_m = cashflow = 0.0

    k1, k2, k3 = mobile_cols(3)
    k1.metric("Entrate mensili", f"€ {entrate_m:,.0f}".replace(",", "."))
    k2.metric("Spese mensili", f"€ {spese_m:,.0f}".replace(",", "."))
    k3.metric("Cash flow mensile (PAC suggerito)", f"€ {cashflow:,.0f}".replace(",", "."))
    card_end()

    card_start()
    tabA, tabB = st.tabs(["📊 Entrate/Spese (Bar)", "🍩 Spese per categoria"])
    with tabA:
        if not dfb.empty:
            df_plot = dfb.copy()
            df_plot["Mensilizzato (€)"] = df_plot["Mensilizzato (€)"] * df_plot["Tipo"].map({"Entrata":1,"Spesa":-1})
            fig_bar = px.bar(df_plot, x="Categoria", y="Mensilizzato (€)", color="Tipo",
                             color_discrete_sequence=COLOR_ES,
                             title="Entrate (+) e Spese (−) mensili")
            st.plotly_chart(brand_fig(fig_bar), use_container_width=True)
    with tabB:
        df_spese = dfb[dfb["Tipo"]=="Spesa"].groupby("Categoria", as_index=False)["Mensilizzato (€)"].sum()
        if df_spese.empty:
            st.info("Aggiungi voci di **Spesa** per vedere il grafico.")
        else:
            fig_pie = px.pie(df_spese, names="Categoria", values="Mensilizzato (€)", hole=0.4,
                             title="Distribuzione spese mensili (budget)",
                             color_discrete_sequence=px.colors.sequential.Teal)
            st.plotly_chart(brand_fig(fig_pie), use_container_width=True)
    card_end()

def storico_target_page():
    header()
    # Storico
    card_start()
    st.subheader("📜 Storico movimenti (Cassa / Competenza)")
    c1, c2 = mobile_cols(2)
    with c1:
        upl = st.file_uploader("Carica Storico (CSV)", type=["csv"], key="hist_csv")
        if upl:
            try:
                df_up = pd.read_csv(upl, parse_dates=["Data"])
                need = ["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Note"]
                if "Ripartizione (mesi)" not in df_up.columns:
                    df_up["Ripartizione (mesi)"] = 1
                if all(n in df_up.columns for n in need):
                    st.session_state.storico_df = df_up[need].copy()
                    st.success("Storico caricato.")
                else:
                    st.error("CSV non valido: servono Data, Tipo, Categoria, Importo, Ripartizione (mesi), Note.")
            except Exception as e:
                st.error(f"Errore CSV: {e}")
    with c2:
        csv_h = st.session_state.storico_df.to_csv(index=False, date_format="%Y-%m-%d").encode("utf-8")
        st.download_button("⬇️ Scarica Storico (CSV)", csv_h, file_name="storico.csv", use_container_width=True)

    df_edit = st.session_state.storico_df.copy()
    df_edit["Data"] = pd.to_datetime(df_edit["Data"], errors="coerce")
    df_edit["Mensile (€)"] = df_edit["Importo"]
    df_edit["Anno"] = df_edit["Data"].dt.year
    df_edit["Mese"] = df_edit["Data"].dt.month
    col_order = ["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Mensile (€)","Anno","Mese","Note"]
    df_edit = df_edit[col_order]

    edited_hist = st.data_editor(
        df_edit,
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Data": st.column_config.DateColumn("Data"),
            "Tipo": st.column_config.SelectboxColumn("Tipo", options=["Entrata","Spesa"]),
            "Categoria": st.column_config.TextColumn("Categoria"),
            "Importo": st.column_config.NumberColumn("Importo", min_value=0.0, step=10.0),
            "Ripartizione (mesi)": st.column_config.NumberColumn("Ripartizione (mesi)", min_value=1, step=1),
            "Mensile (€)": st.column_config.NumberColumn("Mensile (€)", disabled=True),
            "Anno": st.column_config.NumberColumn("Anno", disabled=True),
            "Mese": st.column_config.NumberColumn("Mese", disabled=True),
            "Note": st.column_config.TextColumn("Note"),
        }
    )
    st.session_state.storico_df = edited_hist[["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Note"]].copy()

    if st.button("💾 Salva Storico su Cloud", use_container_width=True):
        try:
            sh = open_sheet()
            save_df(sh, "Storico", st.session_state.storico_df)
            st.success("✅ Storico salvato su Google Sheets.")
        except Exception as e:
            st.error(f"Errore salvataggio: {e}")
    card_end()

    # RIEPILOGHI + Target
    card_start()
    mode = st.radio("Modalità storico", ["Cassa","Competenza"], horizontal=True)
    base = st.session_state.storico_df.copy()
    base["Data"] = pd.to_datetime(base["Data"], errors="coerce")
    base = base.dropna(subset=["Data"])

    if mode == "Cassa":
        dff = base.copy()
        dff["Anno"] = dff["Data"].dt.year
        dff["Mese"] = dff["Data"].dt.month
        dff["Anno-Mese"] = dff["Data"].dt.to_period("M").astype(str)
        dff["Importo_effettivo"] = dff["Importo"]
    else:
        dff = expand_competenza(base)

    # filtri
    st.markdown("### 🔎 Filtri")
    f1, f2 = mobile_cols(2)
    with f1:
        anni = sorted(dff["Anno"].dropna().unique().tolist()) if not dff.empty else []
        idx = len(anni)-1 if anni else 0
        anno_sel = st.selectbox("Anno", options=["Tutti"]+anni, index=idx+1 if anni else 0)
    with f2:
        tipi = ["Entrata","Spesa"]
        tipo_sel = st.multiselect("Tipologia", options=tipi, default=tipi)

    dfg = dff.copy()
    if anno_sel != "Tutti": dfg = dfg[dfg["Anno"] == anno_sel]
    if tipo_sel: dfg = dfg[dfg["Tipo"].isin(tipo_sel)]

    def agg(x):
        e = x.loc[x["Tipo"]=="Entrata","Importo_effettivo"].sum()
        s = x.loc[x["Tipo"]=="Spesa","Importo_effettivo"].sum()
        return e, s, e-s

    E, S, M = agg(dfg)
    m1,m2,m3 = mobile_cols(3)
    m1.metric("Entrate", f"€ {E:,.0f}".replace(",", "."))
    m2.metric("Spese",   f"€ {S:,.0f}".replace(",", "."))
    m3.metric("Margine", f"€ {M:,.0f}".replace(",", "."))
    card_end()

    card_start()
    st.subheader(f"📆 Andamento mensile — {mode}")
    monthly = (
        dfg.groupby(["Anno","Mese","Anno-Mese","Tipo"], as_index=False)["Importo_effettivo"].sum()
          .pivot_table(index=["Anno","Mese","Anno-Mese"], columns="Tipo", values="Importo_effettivo", fill_value=0)
          .reset_index()
          .rename_axis(None, axis=1)
    )
    for col in ["Entrata","Spesa"]:
        if col not in monthly.columns: monthly[col] = 0.0
    monthly["Margine"] = monthly["Entrata"] - monthly["Spesa"]
    st.dataframe(monthly.sort_values(["Anno","Mese"]), use_container_width=True, height=ui_height())

    fig_m = px.line(monthly.sort_values("Anno-Mese"),
                    x="Anno-Mese", y=["Entrata","Spesa","Margine"],
                    markers=True, title=f"Andamento mensile ({mode})",
                    color_discrete_sequence=COLOR_ESM)
    st.plotly_chart(brand_fig(fig_m), use_container_width=True)
    card_end()

    # Target
    card_start()
    st.subheader("🎯 Target mensile per categoria (Spese)")
    st.session_state.targets_df = st.data_editor(
        st.session_state.targets_df.sort_values("Categoria"),
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Categoria": st.column_config.TextColumn("Categoria"),
            "Target mensile (€)": st.column_config.NumberColumn("Target mensile (€)", min_value=0.0, step=10.0)
        }
    )
    if st.button("💾 Salva Target su Cloud", use_container_width=True):
        try:
            sh = open_sheet()
            save_df(sh, "Target", st.session_state.targets_df)
            st.success("✅ Target salvati su Google Sheets.")
        except Exception as e:
            st.error(f"Errore salvataggio: {e}")
    card_end()

    # Confronto mese
    card_start()
    st.subheader("📊 Confronto Target vs Spese (mese selezionato)")
    mesi = sorted(dfg["Anno-Mese"].unique().tolist()) if not dfg.empty else []
    sel = st.selectbox("Seleziona Anno-Mese", options=mesi if mesi else ["—"], index=len(mesi)-1 if mesi else 0)
    if mesi:
        dmes = dfg[dfg["Anno-Mese"] == sel]
        sp_cat = (
            dmes[dmes["Tipo"]=="Spesa"].groupby("Categoria", as_index=False)["Importo_effettivo"].sum()
            .rename(columns={"Importo_effettivo":"Spesa mese (€)"})
        )
        tgt = st.session_state.targets_df.rename(columns={"Target mensile (€)":"Target (€)"})
        comp = pd.merge(tgt, sp_cat, on="Categoria", how="left").fillna({"Spesa mese (€)":0.0})
        comp["Scostamento (€)"] = comp["Spesa mese (€)"] - comp["Target (€)"]
        comp["Esito"] = np.where(comp["Scostamento (€)"]>0, "OVER", "OK")

        st.dataframe(comp.sort_values("Scostamento (€)", ascending=False),
                     use_container_width=True, height=ui_height())

        fig_c = px.bar(comp, x="Categoria", y=["Spesa mese (€)","Target (€)"],
                       barmode="group", title=f"Spese vs Target — {sel} ({mode})",
                       color_discrete_sequence=[BRAND["danger"], BRAND["primary"]])
        st.plotly_chart(brand_fig(fig_c), use_container_width=True)
    else:
        st.info("Nessun mese disponibile nei filtri correnti.")
    card_end()

def simulator_page():
    header()
    # Budget per default PAC
    dfb = st.session_state.budget_df.copy()
    dfb["Mensilizzato (€)"] = dfb.apply(monthly_from_row, axis=1)
    pac_default = max(dfb.loc[dfb["Tipo"]=="Entrata","Mensilizzato (€)"].sum()
                      - dfb.loc[dfb["Tipo"]=="Spesa","Mensilizzato (€)"].sum(), 0)

    card_start()
    st.subheader("💶 Simulatore: obiettivo capitale")
    c1,c2,c3,c4,c5,c6 = mobile_cols(6)
    with c1: pv   = st.number_input("Capitale iniziale (€)", min_value=0, value=115_000, step=1_000)
    with c2: pmt  = st.number_input("PAC mensile (€)", min_value=0, value=int(pac_default), step=100)
    with c3: rann = st.slider("Rendimento annuo (%)", 0.0, 20.0, 10.0, 0.5)/100
    with c4: yrs  = st.slider("Durata (anni)", 1, 40, 20, 1)
    with c5: infl = st.slider("Inflazione (%)", 0.0, 5.0, 2.0, 0.1)/100
    with c6: tax  = st.slider("Tasse plusvalenza (%)", 0.0, 30.0, 26.0, 1.0)/100

    df_sim, anno_1m = simulate_growth(pv, pmt, rann, yrs, infl, tax)
    val_finale_lordo = df_sim.loc[df_sim["Anno"]==yrs, "Valore lordo (€)"].iloc[0]
    val_finale_netto = df_sim.loc[df_sim["Anno"]==yrs, "Valore netto (€)"].iloc[0]
    val_reale_netto  = df_sim.loc[df_sim["Anno"]==yrs, "Valore reale netto (€)"].iloc[0]
    capitale_totale  = pv + pmt*yrs*12

    m1,m2,m3,m4 = mobile_cols(4)
    m1.metric("Lordo finale", f"€ {val_finale_lordo:,.0f}".replace(",", "."))
    m2.metric("Netto finale", f"€ {val_finale_netto:,.0f}".replace(",", "."))
    m3.metric("Netto reale (oggi)", f"€ {val_reale_netto:,.0f}".replace(",", "."))
    m4.metric("Capitale versato", f"€ {capitale_totale:,.0f}".replace(",", "."))
    if anno_1m is not None:
        st.success(f"🎉 1.000.000 € al **{anno_1m}° anno** (lordo).")
    else:
        st.info("Non raggiungi 1M nel periodo selezionato (lordo).")

    fig = px.line(df_sim, x="Anno",
                  y=["Valore lordo (€)","Valore netto (€)","Valore reale netto (€)"],
                  title="Crescita del capitale",
                  color_discrete_sequence=[BRAND["primary"], "#0ea5a6", "#64748b"])
    fig.add_hline(y=1_000_000, line_dash="dot", annotation_text="1M", annotation_position="top left")
    st.plotly_chart(brand_fig(fig), use_container_width=True)
    card_end()

# ================== ENTRYPOINT ==================
if not st.session_state.logged_in:
    login_view()
else:
    # init data
    ensure_session()

    # Sidebar menu
    st.sidebar.title("Menu")
    st.session_state.is_mobile = st.sidebar.toggle("📱 Mobile UI", value=False)
    page = st.sidebar.radio("Seleziona sezione", ["📈 Simulatore", "🧾 Budget", "📜 Storico + Target"])

    if page == "📈 Simulatore":
        simulator_page()
    elif page == "🧾 Budget":
        budget_page()
    else:
        storico_target_page()



