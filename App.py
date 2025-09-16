<<<<<<< HEAD
# app.py
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from dateutil.relativedelta import relativedelta

# ================== CONFIG + THEME (chiaro) ==================
st.set_page_config(
    page_title="Budget + Storico + Simulatore 1M",
    page_icon="💶",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Palette/brand centralizzata (coerente con tema chiaro)
BRAND = {
    "primary": "#0ea5a6",   # teal
    "accent":  "#475569",   # slate-600
    "ok":      "#16a34a",   # green-600
    "warn":    "#f59e0b",   # amber-500
    "danger":  "#ef4444",   # red-500
    "bg":      "#ffffff",
    "bg2":     "#f6fafb",
    "text":    "#0f172a",
}

# Palette grafici
COLOR_ES  = ["#059669", "#ef4444"]                                  # Entrate/Spese
COLOR_ESM = ["#059669", "#ef4444", BRAND["primary"]]                 # Entrate/Spese/Margine

# Logo inline: "salvadanaio teschio coi baffi" (SVG stilizzato)
SKULL_PIGGY_SVG = f"""
<svg width="42" height="42" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
<defs>
  <linearGradient id="g1" x1="0" y1="0" x2="0" y2="64">
    <stop offset="0%" stop-color="{BRAND['primary']}" stop-opacity="0.9"/>
    <stop offset="100%" stop-color="{BRAND['primary']}" stop-opacity="0.7"/>
  </linearGradient>
</defs>
<rect x="8" y="10" width="48" height="40" rx="20" fill="url(#g1)" />
<!-- fessura moneta -->
<rect x="24" y="14" width="16" height="3" rx="1.5" fill="#0b7c7d"/>
<!-- occhi -->
<circle cx="24.5" cy="28" r="2.8" fill="#0f172a"/>
<circle cx="39.5" cy="28" r="2.8" fill="#0f172a"/>
<!-- naso/teschio -->
<path d="M28 34c0 2 2 3 4 3s4-1 4-3" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<!-- baffi -->
<path d="M20 34c3 2 7 2 12 0" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<path d="M32 34c5 2 9 2 12 0" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<!-- gambette -->
<rect x="18" y="48" width="8" height="4" rx="2" fill="#0b7c7d"/>
<rect x="38" y="48" width="8" height="4" rx="2" fill="#0b7c7d"/>
</svg>
"""

# ================== CSS (tema chiaro + card + badge + mobile) ==================
st.markdown(f"""
<style>
:root {{
  --brand: {BRAND["primary"]};
  --accent: {BRAND["accent"]};
  --ok: {BRAND["ok"]};
  --warn: {BRAND["warn"]};
  --danger: {BRAND["danger"]};
  --bg: {BRAND["bg"]};
  --bg2: {BRAND["bg2"]};
  --text: {BRAND["text"]};
}}
/* Globale */
html, body, [data-testid="stAppViewContainer"] {{
  background: var(--bg2);
  color: var(--text);
  font-family: Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
}}
/* Header compatto su mobile */
@media (max-width: 640px) {{
  .block-container {{padding-top: .6rem; padding-bottom: 2rem; padding-left: .6rem; padding-right: .6rem;}}
  header[data-testid="stHeader"] {{height: 2rem;}}
  h1 {{font-size: 1.3rem;}}
  h2 {{font-size: 1.1rem;}}
  h3 {{font-size: 1.0rem;}}
  .stDataFrame {{font-size: .92rem;}}
}}
div[data-testid="stHorizontalBlock"] {{row-gap: 0.5rem;}}

/* Cards */
.card {{
  background: var(--bg);
  border: 1px solid rgba(2,6,23,0.06);
  border-radius: 16px;
  padding: 1rem 1rem;
  box-shadow: 0 1px 2px rgba(2,6,23,0.04), 0 4px 12px rgba(2,6,23,0.04);
  margin-bottom: 1rem;
}}
/* Metriche come card */
[data-testid="stMetric"] {{
  background: var(--bg);
  border:1px solid rgba(2,6,23,0.06);
  border-radius:16px;
  padding:.6rem .8rem;
}}
[data-testid="stMetricValue"] {{ color: var(--text); }}

/* Pulsanti primari */
button[kind="primary"] {{ background: var(--brand) !important; border-color: var(--brand) !important; }}
button:hover[kind="primary"] {{ filter: brightness(0.95); }}

/* Badge */
.badge {{ display:inline-block; padding:.2rem .6rem; border-radius:999px; font-size:.8rem; }}
.badge-ok {{ background: rgba(22,163,74,.12); color: var(--ok); border:1px solid rgba(22,163,74,.25); }}
.badge-over {{ background: rgba(239,68,68,.10); color: var(--danger); border:1px solid rgba(239,68,68,.25); }}

/* Header logo + title */
.app-header {{
  display:flex; align-items:center; gap:.75rem; margin:.25rem 0 1rem 0;
}}
.app-title {{
  font-weight:700; letter-spacing:.2px; color: var(--text);
}}
</style>
""", unsafe_allow_html=True)

# ================== MOBILE & UI HELPERS ==================
st.sidebar.title("Impostazioni")
is_mobile_toggle = st.sidebar.toggle("📱 Modalità Mobile", value=False, help="Impila colonne e compatta grafici/tabelle")
st.session_state.is_mobile = is_mobile_toggle

def mobile_cols(n: int):
    """Sempre n 'contenitori'; su mobile impilati verticalmente."""
    if st.session_state.get("is_mobile", False):
        parent = st.container()
        return [parent.container() for _ in range(n)]
    else:
        return st.columns(n)

def brand_fig(fig):
    """Tema Plotly uniforme + spaziatura compatta."""
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=10, r=10, t=48, b=10),
        font=dict(family="Inter, system-ui, sans-serif", size=13, color=BRAND["text"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.2),
        title_x=0.02,
        title_font=dict(size=16, color=BRAND["text"]),
    )
    return fig

def ui_height(desktop: int = 520, mobile: int = 360):
    """Altezze tabelle/editor mai None (Streamlit richiede int o 'stretch')."""
    return mobile if st.session_state.get("is_mobile", False) else desktop

def card_start():
    st.markdown('<div class="card">', unsafe_allow_html=True)

def card_end():
    st.markdown('</div>', unsafe_allow_html=True)

# ================== AUTH (DEMO) ==================
USERS = {"demo": "demo123"}

def ensure_session():
    if "auth" not in st.session_state:
        st.session_state.auth = False
    if "username" not in st.session_state:
        st.session_state.username = None
    if "categories" not in st.session_state:
        st.session_state.categories = [
            "Affitto/Mutuo","Bollette","Spesa alimentare","Trasporti","Auto/Carburante",
            "Assicurazioni","Telefono/Internet","Salute/Farmaci","Istruzione/Corsi",
            "Ristoranti/Bar","Tempo libero","Viaggi/Vacanze","Sport/Fitness",
            "Abbigliamento","Regali/Donazioni","Altro"
        ]
    if "budget_df" not in st.session_state:
        st.session_state.budget_df = pd.DataFrame([
            {"Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Frequenza":"Mensile"},
            {"Tipo":"Entrata","Categoria":"Altre entrate","Importo":200.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Affitto/Mutuo","Importo":800.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Bollette","Importo":200.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Spesa alimentare","Importo":350.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Assicurazioni","Importo":600.0,"Frequenza":"Annuale"},
        ])
    if "pac_suggerito" not in st.session_state:
        st.session_state.pac_suggerito = 1000.0
    # Storico con ripartizione per competenza
    if "storico_df" not in st.session_state:
        st.session_state.storico_df = pd.DataFrame([
            {"Data":"2025-01-10","Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Ripartizione (mesi)":1,"Note":"Gennaio"},
            {"Data":"2025-01-15","Tipo":"Spesa","Categoria":"Affitto/Mutuo","Importo":800.0,"Ripartizione (mesi)":1,"Note":""},
            {"Data":"2025-01-20","Tipo":"Spesa","Categoria":"Spesa alimentare","Importo":300.0,"Ripartizione (mesi)":1,"Note":""},
            {"Data":"2025-02-10","Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Ripartizione (mesi)":1,"Note":"Febbraio"},
            {"Data":"2025-02-18","Tipo":"Spesa","Categoria":"Bollette","Importo":180.0,"Ripartizione (mesi)":1,"Note":"Luce/Gas"},
        ])
    st.session_state.storico_df["Data"] = pd.to_datetime(st.session_state.storico_df["Data"], errors="coerce")
    # Target per categoria
    if "targets_df" not in st.session_state:
        st.session_state.targets_df = pd.DataFrame({
            "Categoria": st.session_state.categories,
            "Target mensile (€)": [0.0]*len(st.session_state.categories)
        })

def login_view():
    st.markdown(f'<div class="app-header">{SKULL_PIGGY_SVG}<div class="app-title">🔐 Login</div></div>', unsafe_allow_html=True)
    st.caption("Demo — credenziali nel dizionario USERS nel codice.")
    user = st.text_input("Username")
    pwd = st.text_input("Password", type="password")
    c1, c2 = mobile_cols(2)
    with c1:
        if st.button("Accedi", use_container_width=True):
            if user in USERS and USERS[user] == pwd:
                st.session_state.auth = True
                st.session_state.username = user
                st.success(f"Benvenuto, {user}!")
                st.rerun()
            else:
                st.error("Credenziali non valide.")
    with c2:
        st.info("Utente demo: **demo** — Password: **demo123**")

def app_header():
    left, right = mobile_cols(2)
    with left:
        st.markdown(f'<div class="app-header">{SKULL_PIGGY_SVG}<div class="app-title">Budget + Storico + Simulatore 1M</div></div>', unsafe_allow_html=True)
        st.write(f"👋 Ciao **{st.session_state.username}**")
    with right:
        st.write("")
        if st.button("Esci", use_container_width=True):
            st.session_state.auth = False
            st.session_state.username = None
            st.rerun()

# ================== UTILS FINANZA ==================
def monthly_rate(annual_rate: float) -> float:
    return (1 + annual_rate) ** (1/12) - 1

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
    return amt if row["Frequenza"] == "Mensile" else amt / 12.0

def expand_competenza(df_hist: pd.DataFrame) -> pd.DataFrame:
    """Spalma ogni movimento su 'Ripartizione (mesi)' mesi a partire da Data (competenza)."""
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
                "Tipo": r["Tipo"],
                "Categoria": r["Categoria"],
                "Importo_spalmato": quota
            })
    return pd.DataFrame(rows)

# ================== PAGINE ==================
def budget_page():
    app_header()

    # ---- Categorie personalizzate ----
    card_start()
    st.subheader("📂 Categorie di spesa personalizzate")
    c1, c2 = mobile_cols(2)
    with c1:
        st.write(", ".join(st.session_state.categories))
        new_cat = st.text_input("Aggiungi una nuova categoria")
        if st.button("➕ Aggiungi categoria", use_container_width=True):
            name = new_cat.strip()
            if name and name not in st.session_state.categories:
                st.session_state.categories.append(name)
                if name not in st.session_state.targets_df["Categoria"].values:
                    st.session_state.targets_df = pd.concat([
                        st.session_state.targets_df,
                        pd.DataFrame([{"Categoria": name, "Target mensile (€)": 0.0}])
                    ], ignore_index=True)
                st.success(f"Categoria '{name}' aggiunta.")
            elif name in st.session_state.categories:
                st.warning("Categoria già presente.")
            else:
                st.warning("Inserisci un nome valido.")
    with c2:
        to_remove = st.multiselect("Rimuovi categorie", st.session_state.categories)
        if st.button("🗑️ Rimuovi selezionate", use_container_width=True):
            st.session_state.categories = [c for c in st.session_state.categories if c not in to_remove]
            st.session_state.targets_df = st.session_state.targets_df[~st.session_state.targets_df["Categoria"].isin(to_remove)]
            st.success("Categorie aggiornate.")
    card_end()

    # ---- Target mensili per categoria ----
    card_start()
    st.subheader("🎯 Target mensile per categoria (Spese)")
    st.session_state.targets_df = st.data_editor(
        st.session_state.targets_df.sort_values("Categoria"),
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Categoria": st.column_config.SelectboxColumn("Categoria", options=sorted(set(st.session_state.categories))),
            "Target mensile (€)": st.column_config.NumberColumn("Target mensile (€)", min_value=0.0, step=10.0)
        }
    )
    card_end()

    # ---- Budget ricorrente (per calcolo PAC) ----
    card_start()
    st.subheader("✏️ Budget ricorrente (per calcolo PAC suggerito)")
    colu1, colu2 = mobile_cols(2)
    with colu1:
        uploaded = st.file_uploader("Carica budget (CSV)", type=["csv"], key="budget_upl")
        if uploaded:
            try:
                df_up = pd.read_csv(uploaded)
                keep_cols = ["Tipo","Categoria","Importo","Frequenza"]
                if all(c in df_up.columns for c in keep_cols):
                    st.session_state.budget_df = df_up[keep_cols].copy()
                    st.success("Budget caricato.")
                else:
                    st.error("CSV non valido. Colonne richieste: Tipo, Categoria, Importo, Frequenza.")
            except Exception as e:
                st.error(f"Errore lettura CSV: {e}")
    with colu2:
        csv = st.session_state.budget_df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Scarica budget (CSV)", csv, file_name="budget.csv", mime="text/csv", use_container_width=True)

    edited = st.data_editor(
        st.session_state.budget_df,
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Tipo": st.column_config.SelectboxColumn("Tipo", options=["Entrata","Spesa"]),
            "Categoria": st.column_config.SelectboxColumn("Categoria", options=st.session_state.categories + ["Stipendio","Altre entrate"]),
            "Importo": st.column_config.NumberColumn("Importo", min_value=0, step=10),
            "Frequenza": st.column_config.SelectboxColumn("Frequenza", options=["Mensile","Annuale"]),
        }
    )
    st.session_state.budget_df = edited

    dfb = st.session_state.budget_df.copy()
    if not dfb.empty:
        dfb["Mensilizzato (€)"] = dfb.apply(monthly_from_row, axis=1)
        entrate_m = dfb.loc[dfb["Tipo"]=="Entrata","Mensilizzato (€)"].sum()
        spese_m = dfb.loc[dfb["Tipo"]=="Spesa","Mensilizzato (€)"].sum()
        cashflow_m = entrate_m - spese_m
    else:
        entrate_m = spese_m = cashflow_m = 0.0

    m1, m2, m3 = mobile_cols(3)
    m1.metric("Entrate mensili", f"€ {entrate_m:,.0f}".replace(",", "."))
    m2.metric("Spese mensili", f"€ {spese_m:,.0f}".replace(",", "."))
    m3.metric("Cash flow mensile (PAC suggerito)", f"€ {cashflow_m:,.0f}".replace(",", "."))
    st.session_state.pac_suggerito = max(cashflow_m, 0.0)

    if not dfb.empty:
        tabA, tabB = st.tabs(["📊 Bar Entrate/Spese mensili", "🍩 Donut spese per categoria"])
        with tabA:
            df_plot = dfb.copy()
            df_plot["Mensilizzato (€)"] = df_plot["Mensilizzato (€)"] * df_plot["Tipo"].map({"Entrata":1,"Spesa":-1})
            fig_bar = px.bar(
                df_plot, x="Categoria", y="Mensilizzato (€)", color="Tipo",
                color_discrete_sequence=COLOR_ES,
                title="Entrate (+) e Spese (−) mensili (budget ricorrente)"
            )
            st.plotly_chart(brand_fig(fig_bar), use_container_width=True)
        with tabB:
            df_spese = dfb[dfb["Tipo"]=="Spesa"].groupby("Categoria", as_index=False)["Mensilizzato (€)"].sum()
            if df_spese.empty:
                st.info("Aggiungi qualche **Spesa** per vedere il grafico.")
            else:
                fig_pie = px.pie(
                    df_spese, names="Categoria", values="Mensilizzato (€)", hole=0.4,
                    title="Distribuzione spese mensili per categoria (budget ricorrente)",
                    color_discrete_sequence=px.colors.sequential.Teal
                )
                st.plotly_chart(brand_fig(fig_pie), use_container_width=True)
    card_end()

    # ---- STORICO: CASSA vs COMPETENZA ----
    card_start()
    st.subheader("📜 Storico movimenti (Cassa / Competenza)")
    colh1, colh2 = mobile_cols(2)
    with colh1:
        uploaded_h = st.file_uploader("Carica storico (CSV)", type=["csv"], key="storico_upl")
        if uploaded_h:
            try:
                df_up = pd.read_csv(uploaded_h, parse_dates=["Data"])
                keep = ["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Note"]
                if "Ripartizione (mesi)" not in df_up.columns:
                    df_up["Ripartizione (mesi)"] = 1
                if all(c in df_up.columns for c in keep):
                    st.session_state.storico_df = df_up[keep].copy()
                    st.success("Storico caricato.")
                else:
                    st.error("CSV non valido. Colonne richieste: Data, Tipo, Categoria, Importo, Ripartizione (mesi), Note")
            except Exception as e:
                st.error(f"Errore lettura CSV: {e}")
    with colh2:
        csv_h = st.session_state.storico_df.to_csv(index=False, date_format="%Y-%m-%d").encode("utf-8")
        st.download_button("⬇️ Scarica storico (CSV)", csv_h, file_name="storico_movimenti.csv", mime="text/csv", use_container_width=True)

    df_edit = st.session_state.storico_df.copy()
    df_edit["Data"] = pd.to_datetime(df_edit["Data"], errors="coerce")
    df_edit["Mensile (€)"] = df_edit["Importo"]  # per cassa coincide
    df_edit["Anno"] = df_edit["Data"].dt.year
    df_edit["Mese"] = df_edit["Data"].dt.month
    col_order = ["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Mensile (€)","Anno","Mese","Note"]
    df_edit = df_edit[col_order]

    cat_options = st.session_state.categories + ["Stipendio","Altre entrate"]
    edited_hist = st.data_editor(
        df_edit,
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Data": st.column_config.DateColumn("Data"),
            "Tipo": st.column_config.SelectboxColumn("Tipo", options=["Entrata","Spesa"]),
            "Categoria": st.column_config.SelectboxColumn("Categoria", options=sorted(set(cat_options))),
            "Importo": st.column_config.NumberColumn("Importo", min_value=0.0, step=10.0),
            "Ripartizione (mesi)": st.column_config.NumberColumn("Ripartizione (mesi)", min_value=1, step=1),
            "Mensile (€)": st.column_config.NumberColumn("Mensile (€)", disabled=True),
            "Anno": st.column_config.NumberColumn("Anno", disabled=True),
            "Mese": st.column_config.NumberColumn("Mese", disabled=True),
            "Note": st.column_config.TextColumn("Note"),
        }
    )
    st.session_state.storico_df = edited_hist[["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Note"]].copy()
    card_end()

    # ---- Riepiloghi, KPI e Grafici ----
    card_start()
    mode = st.radio("Modalità storico", ["Cassa","Competenza"], horizontal=True)
    dfh_base = st.session_state.storico_df.copy()
    dfh_base["Data"] = pd.to_datetime(dfh_base["Data"], errors="coerce")
    dfh_base = dfh_base.dropna(subset=["Data"])

    if mode == "Cassa":
        dfh = dfh_base.copy()
        dfh["Anno"] = dfh["Data"].dt.year
        dfh["Mese"] = dfh["Data"].dt.month
        dfh["Anno-Mese"] = dfh["Data"].dt.to_period("M").astype(str)
        dfh["Importo_effettivo"] = dfh["Importo"]
    else:
        df_exp = expand_competenza(dfh_base)
        if df_exp.empty:
            dfh = pd.DataFrame(columns=["Anno","Mese","Anno-Mese","Tipo","Categoria","Importo_effettivo"])
        else:
            df_exp["Anno-Mese"] = df_exp["Data_comp"].dt.to_period("M").astype(str)
            dfh = df_exp.rename(columns={"Importo_spalmato":"Importo_effettivo"})[["Anno","Mese","Anno-Mese","Tipo","Categoria","Importo_effettivo"]]

    # Filtri
    st.markdown("### 🔎 Filtri storico")
    colf1, colf2 = mobile_cols(2)
    with colf1:
        anni_disponibili = sorted(dfh["Anno"].dropna().unique().tolist()) if not dfh.empty else []
        default_idx = len(anni_disponibili)-1 if anni_disponibili else 0
        anno_sel = st.selectbox("Anno", options=["Tutti"] + anni_disponibili, index=default_idx+1 if anni_disponibili else 0)
    with colf2:
        tipi = ["Entrata","Spesa"]
        tipo_sel = st.multiselect("Tipologia", options=tipi, default=tipi)

    dff = dfh.copy()
    if anno_sel != "Tutti":
        dff = dff[dff["Anno"] == anno_sel]
    if tipo_sel:
        dff = dff[dff["Tipo"].isin(tipo_sel)]

    # KPI
    def agg_e_s(x):
        e = x.loc[x["Tipo"]=="Entrata","Importo_effettivo"].sum()
        s = x.loc[x["Tipo"]=="Spesa","Importo_effettivo"].sum()
        return e, s, e - s

    entrA, spA, margA = agg_e_s(dff)
    k1, k2, k3 = mobile_cols(3)
    k1.metric("Entrate (filtri)", f"€ {entrA:,.0f}".replace(",", "."))
    k2.metric("Spese (filtri)", f"€ {spA:,.0f}".replace(",", "."))
    k3.metric("Margine (filtri)", f"€ {margA:,.0f}".replace(",", "."))
    card_end()

    # Riepilogo Mensile
    card_start()
    st.subheader(f"📆 Riepilogo Mensile — {mode}")
    monthly = (
        dff.groupby(["Anno","Mese","Anno-Mese","Tipo"], as_index=False)["Importo_effettivo"].sum()
          .pivot_table(index=["Anno","Mese","Anno-Mese"], columns="Tipo", values="Importo_effettivo", fill_value=0)
          .reset_index()
          .rename_axis(None, axis=1)
    )
    for col in ["Entrata","Spesa"]:
        if col not in monthly.columns:
            monthly[col] = 0.0
    monthly["Margine"] = monthly["Entrata"] - monthly["Spesa"]
    st.dataframe(monthly.sort_values(["Anno","Mese"]), use_container_width=True, height=ui_height())

    fig_m = px.line(
        monthly.sort_values("Anno-Mese"),
        x="Anno-Mese", y=["Entrata","Spesa","Margine"],
        markers=True, title=f"Andamento mensile ({mode})",
        color_discrete_sequence=COLOR_ESM
    )
    st.plotly_chart(brand_fig(fig_m), use_container_width=True)
    card_end()

    # Riepilogo Annuale
    card_start()
    st.subheader(f"📅 Riepilogo Annuale — {mode}")
    annual = (
        dff.groupby(["Anno","Tipo"], as_index=False)["Importo_effettivo"].sum()
          .pivot_table(index=["Anno"], columns="Tipo", values="Importo_effettivo", fill_value=0)
          .reset_index()
          .rename_axis(None, axis=1)
    )
    for col in ["Entrata","Spesa"]:
        if col not in annual.columns:
            annual[col] = 0.0
    annual["Margine"] = annual["Entrata"] - annual["Spesa"]
    st.dataframe(annual.sort_values("Anno"), use_container_width=True, height=ui_height())

    fig_a = px.bar(
        annual.sort_values("Anno"),
        x="Anno", y=["Entrata","Spesa","Margine"],
        barmode="group", title=f"Confronto annuale ({mode})",
        color_discrete_sequence=COLOR_ESM
    )
    st.plotly_chart(brand_fig(fig_a), use_container_width=True)
    card_end()

    # Confronto Target vs Spese per categoria (mese scelto)
    card_start()
    st.subheader("🎯 Confronto Target vs Spese per categoria (mese selezionato)")
    mesi_disponibili = sorted(dff["Anno-Mese"].unique().tolist()) if not dff.empty else []
    sel_idx = len(mesi_disponibili)-1 if mesi_disponibili else 0
    mese_rif = st.selectbox("Seleziona Anno-Mese",
                            options=mesi_disponibili if mesi_disponibili else ["—"],
                            index=sel_idx if mesi_disponibili else 0)

    if mesi_disponibili:
        dff_mese = dff[dff["Anno-Mese"] == mese_rif]
        sp_cat = (
            dff_mese[dff_mese["Tipo"]=="Spesa"]
            .groupby("Categoria", as_index=False)["Importo_effettivo"].sum()
            .rename(columns={"Importo_effettivo":"Spesa mese (€)"})
        )
        tgt = st.session_state.targets_df.rename(columns={"Target mensile (€)":"Target (€)"})
        comp = pd.merge(tgt, sp_cat, on="Categoria", how="left").fillna({"Spesa mese (€)":0.0})
        comp["Scostamento (€)"] = comp["Spesa mese (€)"] - comp["Target (€)"]
        comp["Esito"] = np.where(comp["Scostamento (€)"]>0, "OVER", "OK")

        # Tabella interattiva
        st.dataframe(comp.sort_values("Scostamento (€)", ascending=False),
                     use_container_width=True, height=ui_height())

        # Badge estetici
        def _badge(esito):
            return f'<span class="badge {"badge-over" if esito=="OVER" else "badge-ok"}">{esito}</span>'
        comp_show = comp.copy()
        comp_show["Esito"] = comp_show["Esito"].apply(_badge)
        st.markdown("**Esito per categoria**")
        st.write(comp_show.to_html(escape=False, index=False), unsafe_allow_html=True)

        fig_comp = px.bar(
            comp, x="Categoria", y=["Spesa mese (€)","Target (€)"],
            barmode="group", title=f"Spese vs Target — {mese_rif} ({mode})",
            color_discrete_sequence=[BRAND["danger"], BRAND["primary"]]
        )
        st.plotly_chart(brand_fig(fig_comp), use_container_width=True)
    else:
        st.info("Nessun mese disponibile nei filtri correnti.")
    card_end()

def simulator_page():
    app_header()

    card_start()
    st.subheader("💶 Simulatore per raggiungere 1 Milione")
    st.caption("Capitale iniziale + PAC mensile, rendimento composto, inflazione e tasse. Integra il PAC dal tuo Budget.")
    card_end()

    pac_default = st.session_state.get("pac_suggerito", 1000.0)

    with st.sidebar:
        st.header("Parametri simulatore")
        pv = st.number_input("Capitale iniziale (€)", min_value=0, value=115_000, step=1_000)
        pmt = st.number_input("Versamento mensile (€)", min_value=0, value=int(pac_default), step=100)
        r_ann = st.slider("Rendimento annuo atteso (%)", 0.0, 20.0, 10.0, 0.5) / 100
        anni = st.slider("Durata (anni)", 1, 40, 20, 1)
        infl = st.slider("Inflazione media annua (%)", 0.0, 5.0, 2.0, 0.1) / 100
        tax = st.slider("Tasse su plusvalenza (%)", 0.0, 30.0, 26.0, 1.0) / 100

    df, anno_1m = simulate_growth(pv, pmt, r_ann, anni, infl, tax)

    card_start()
    c1, c2, c3, c4 = mobile_cols(4)
    val_finale_lordo = df.loc[df["Anno"] == anni, "Valore lordo (€)"].iloc[0]
    val_finale_netto = df.loc[df["Anno"] == anni, "Valore netto (€)"].iloc[0]
    val_reale_netto = df.loc[df["Anno"] == anni, "Valore reale netto (€)"].iloc[0]
    capitale_totale = pv + pmt * anni * 12

    c1.metric("Valore finale lordo", f"€ {val_finale_lordo:,.0f}".replace(",", "."))
    c2.metric("Valore finale netto (post-tasse)", f"€ {val_finale_netto:,.0f}".replace(",", "."))
    c3.metric("Valore reale netto (oggi)", f"€ {val_reale_netto:,.0f}".replace(",", "."))
    c4.metric("Capitale versato", f"€ {capitale_totale:,.0f}".replace(",", "."))
    card_end()

    card_start()
    if anno_1m is not None:
        st.success(f"🎉 Superi 1.000.000 € al **{anno_1m}° anno** (lordo).")
    else:
        st.info("Non superi 1.000.000 € entro l'orizzonte selezionato (lordo).")
    card_end()

    card_start()
    st.subheader("🎯 Obiettivo di risparmio")
    c_goal1, c_goal2, c_goal3 = mobile_cols(3)
    with c_goal1:
        target_fv = st.number_input("Obiettivo capitale (€)", min_value=0, value=1_000_000, step=50_000)
    with c_goal2:
        anni_goal = st.number_input("Anni per raggiungerlo", min_value=1, value=int(anni), step=1)
    with c_goal3:
        r_ann_goal = st.number_input("Rendimento annuo atteso (%)", min_value=0.0, value=float(r_ann*100), step=0.5) / 100

    pmt_req = required_monthly_pmt_for_goal(target_fv, pv, r_ann_goal, int(anni_goal))
    d_ok = pmt >= pmt_req
    delta = pmt - pmt_req

    g1, g2, g3 = mobile_cols(3)
    g1.metric("PAC richiesto", f"€ {pmt_req:,.0f}/mese".replace(",", "."))
    g2.metric("PAC attuale", f"€ {pmt:,.0f}/mese".replace(",", "."))
    if d_ok:
        g3.success(f"✅ Sei sopra di **€ {delta:,.0f}/mese**".replace(",", "."))
    else:
        g3.error(f"❌ Ti mancano **€ {abs(delta):,.0f}/mese**".replace(",", "."))
    card_end()

    tab1, tab2 = st.tabs(["📈 Grafico", "📋 Tabella"])
    with tab1:
        fig = px.line(
            df,
            x="Anno",
            y=["Valore lordo (€)", "Valore netto (€)", "Valore reale netto (€)"],
            labels={"value": "€", "variable": "Serie"},
            title="Crescita del capitale nel tempo",
            color_discrete_sequence=[BRAND["primary"], "#0ea5a6", "#64748b"],
        )
        fig.add_hline(y=500_000, line_dash="dot", annotation_text="500k", annotation_position="top left")
        fig.add_hline(y=750_000, line_dash="dot", annotation_text="750k", annotation_position="top left")
        fig.add_hline(y=1_000_000, line_dash="dot", annotation_text="1M", annotation_position="top left")
        st.plotly_chart(brand_fig(fig), use_container_width=True)

    with tab2:
        fmt_cols = ["Valore lordo (€)","Valore netto (€)","Capitale versato (€)","Tasse ipotetiche (€)","Valore reale lordo (€)","Valore reale netto (€)"]
        st.dataframe(
            df.style.format({c: "€ {:,.0f}".format for c in fmt_cols})
              .highlight_between(subset=["Valore lordo (€)"], left=1_000_000, right=10_000_000, color="#e6ffe6"),
            use_container_width=True,
            height=ui_height()
        )

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Scarica simulazione (CSV)", csv, file_name="simulazione_1M.csv", mime="text/csv", use_container_width=True)

# ================== ROUTER ==================
ensure_session()

if not st.session_state.auth:
    login_view()
else:
    page = st.sidebar.radio("Pagine", ["🧾 Budget + Storico", "📈 Simulatore"])
    if page == "🧾 Budget + Storico":
        budget_page()
    else:
        simulator_page()



=======
# app.py
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from dateutil.relativedelta import relativedelta

# ================== CONFIG + THEME (chiaro) ==================
st.set_page_config(
    page_title="Budget + Storico + Simulatore 1M",
    page_icon="💶",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Palette/brand centralizzata (coerente con tema chiaro)
BRAND = {
    "primary": "#0ea5a6",   # teal
    "accent":  "#475569",   # slate-600
    "ok":      "#16a34a",   # green-600
    "warn":    "#f59e0b",   # amber-500
    "danger":  "#ef4444",   # red-500
    "bg":      "#ffffff",
    "bg2":     "#f6fafb",
    "text":    "#0f172a",
}

# Palette grafici
COLOR_ES  = ["#059669", "#ef4444"]                                  # Entrate/Spese
COLOR_ESM = ["#059669", "#ef4444", BRAND["primary"]]                 # Entrate/Spese/Margine

# Logo inline: "salvadanaio teschio coi baffi" (SVG stilizzato)
SKULL_PIGGY_SVG = f"""
<svg width="42" height="42" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
<defs>
  <linearGradient id="g1" x1="0" y1="0" x2="0" y2="64">
    <stop offset="0%" stop-color="{BRAND['primary']}" stop-opacity="0.9"/>
    <stop offset="100%" stop-color="{BRAND['primary']}" stop-opacity="0.7"/>
  </linearGradient>
</defs>
<rect x="8" y="10" width="48" height="40" rx="20" fill="url(#g1)" />
<!-- fessura moneta -->
<rect x="24" y="14" width="16" height="3" rx="1.5" fill="#0b7c7d"/>
<!-- occhi -->
<circle cx="24.5" cy="28" r="2.8" fill="#0f172a"/>
<circle cx="39.5" cy="28" r="2.8" fill="#0f172a"/>
<!-- naso/teschio -->
<path d="M28 34c0 2 2 3 4 3s4-1 4-3" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<!-- baffi -->
<path d="M20 34c3 2 7 2 12 0" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<path d="M32 34c5 2 9 2 12 0" stroke="#0f172a" stroke-width="2" stroke-linecap="round"/>
<!-- gambette -->
<rect x="18" y="48" width="8" height="4" rx="2" fill="#0b7c7d"/>
<rect x="38" y="48" width="8" height="4" rx="2" fill="#0b7c7d"/>
</svg>
"""

# ================== CSS (tema chiaro + card + badge + mobile) ==================
st.markdown(f"""
<style>
:root {{
  --brand: {BRAND["primary"]};
  --accent: {BRAND["accent"]};
  --ok: {BRAND["ok"]};
  --warn: {BRAND["warn"]};
  --danger: {BRAND["danger"]};
  --bg: {BRAND["bg"]};
  --bg2: {BRAND["bg2"]};
  --text: {BRAND["text"]};
}}
/* Globale */
html, body, [data-testid="stAppViewContainer"] {{
  background: var(--bg2);
  color: var(--text);
  font-family: Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
}}
/* Header compatto su mobile */
@media (max-width: 640px) {{
  .block-container {{padding-top: .6rem; padding-bottom: 2rem; padding-left: .6rem; padding-right: .6rem;}}
  header[data-testid="stHeader"] {{height: 2rem;}}
  h1 {{font-size: 1.3rem;}}
  h2 {{font-size: 1.1rem;}}
  h3 {{font-size: 1.0rem;}}
  .stDataFrame {{font-size: .92rem;}}
}}
div[data-testid="stHorizontalBlock"] {{row-gap: 0.5rem;}}

/* Cards */
.card {{
  background: var(--bg);
  border: 1px solid rgba(2,6,23,0.06);
  border-radius: 16px;
  padding: 1rem 1rem;
  box-shadow: 0 1px 2px rgba(2,6,23,0.04), 0 4px 12px rgba(2,6,23,0.04);
  margin-bottom: 1rem;
}}
/* Metriche come card */
[data-testid="stMetric"] {{
  background: var(--bg);
  border:1px solid rgba(2,6,23,0.06);
  border-radius:16px;
  padding:.6rem .8rem;
}}
[data-testid="stMetricValue"] {{ color: var(--text); }}

/* Pulsanti primari */
button[kind="primary"] {{ background: var(--brand) !important; border-color: var(--brand) !important; }}
button:hover[kind="primary"] {{ filter: brightness(0.95); }}

/* Badge */
.badge {{ display:inline-block; padding:.2rem .6rem; border-radius:999px; font-size:.8rem; }}
.badge-ok {{ background: rgba(22,163,74,.12); color: var(--ok); border:1px solid rgba(22,163,74,.25); }}
.badge-over {{ background: rgba(239,68,68,.10); color: var(--danger); border:1px solid rgba(239,68,68,.25); }}

/* Header logo + title */
.app-header {{
  display:flex; align-items:center; gap:.75rem; margin:.25rem 0 1rem 0;
}}
.app-title {{
  font-weight:700; letter-spacing:.2px; color: var(--text);
}}
</style>
""", unsafe_allow_html=True)

# ================== MOBILE & UI HELPERS ==================
st.sidebar.title("Impostazioni")
is_mobile_toggle = st.sidebar.toggle("📱 Modalità Mobile", value=False, help="Impila colonne e compatta grafici/tabelle")
st.session_state.is_mobile = is_mobile_toggle

def mobile_cols(n: int):
    """Sempre n 'contenitori'; su mobile impilati verticalmente."""
    if st.session_state.get("is_mobile", False):
        parent = st.container()
        return [parent.container() for _ in range(n)]
    else:
        return st.columns(n)

def brand_fig(fig):
    """Tema Plotly uniforme + spaziatura compatta."""
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=10, r=10, t=48, b=10),
        font=dict(family="Inter, system-ui, sans-serif", size=13, color=BRAND["text"]),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", y=-0.2),
        title_x=0.02,
        title_font=dict(size=16, color=BRAND["text"]),
    )
    return fig

def ui_height(desktop: int = 520, mobile: int = 360):
    """Altezze tabelle/editor mai None (Streamlit richiede int o 'stretch')."""
    return mobile if st.session_state.get("is_mobile", False) else desktop

def card_start():
    st.markdown('<div class="card">', unsafe_allow_html=True)

def card_end():
    st.markdown('</div>', unsafe_allow_html=True)

# ================== AUTH (DEMO) ==================
USERS = {"demo": "demo123"}

def ensure_session():
    if "auth" not in st.session_state:
        st.session_state.auth = False
    if "username" not in st.session_state:
        st.session_state.username = None
    if "categories" not in st.session_state:
        st.session_state.categories = [
            "Affitto/Mutuo","Bollette","Spesa alimentare","Trasporti","Auto/Carburante",
            "Assicurazioni","Telefono/Internet","Salute/Farmaci","Istruzione/Corsi",
            "Ristoranti/Bar","Tempo libero","Viaggi/Vacanze","Sport/Fitness",
            "Abbigliamento","Regali/Donazioni","Altro"
        ]
    if "budget_df" not in st.session_state:
        st.session_state.budget_df = pd.DataFrame([
            {"Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Frequenza":"Mensile"},
            {"Tipo":"Entrata","Categoria":"Altre entrate","Importo":200.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Affitto/Mutuo","Importo":800.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Bollette","Importo":200.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Spesa alimentare","Importo":350.0,"Frequenza":"Mensile"},
            {"Tipo":"Spesa","Categoria":"Assicurazioni","Importo":600.0,"Frequenza":"Annuale"},
        ])
    if "pac_suggerito" not in st.session_state:
        st.session_state.pac_suggerito = 1000.0
    # Storico con ripartizione per competenza
    if "storico_df" not in st.session_state:
        st.session_state.storico_df = pd.DataFrame([
            {"Data":"2025-01-10","Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Ripartizione (mesi)":1,"Note":"Gennaio"},
            {"Data":"2025-01-15","Tipo":"Spesa","Categoria":"Affitto/Mutuo","Importo":800.0,"Ripartizione (mesi)":1,"Note":""},
            {"Data":"2025-01-20","Tipo":"Spesa","Categoria":"Spesa alimentare","Importo":300.0,"Ripartizione (mesi)":1,"Note":""},
            {"Data":"2025-02-10","Tipo":"Entrata","Categoria":"Stipendio","Importo":2000.0,"Ripartizione (mesi)":1,"Note":"Febbraio"},
            {"Data":"2025-02-18","Tipo":"Spesa","Categoria":"Bollette","Importo":180.0,"Ripartizione (mesi)":1,"Note":"Luce/Gas"},
        ])
    st.session_state.storico_df["Data"] = pd.to_datetime(st.session_state.storico_df["Data"], errors="coerce")
    # Target per categoria
    if "targets_df" not in st.session_state:
        st.session_state.targets_df = pd.DataFrame({
            "Categoria": st.session_state.categories,
            "Target mensile (€)": [0.0]*len(st.session_state.categories)
        })

def login_view():
    st.markdown(f'<div class="app-header">{SKULL_PIGGY_SVG}<div class="app-title">🔐 Login</div></div>', unsafe_allow_html=True)
    st.caption("Demo — credenziali nel dizionario USERS nel codice.")
    user = st.text_input("Username")
    pwd = st.text_input("Password", type="password")
    c1, c2 = mobile_cols(2)
    with c1:
        if st.button("Accedi", use_container_width=True):
            if user in USERS and USERS[user] == pwd:
                st.session_state.auth = True
                st.session_state.username = user
                st.success(f"Benvenuto, {user}!")
                st.rerun()
            else:
                st.error("Credenziali non valide.")
    with c2:
        st.info("Utente demo: **demo** — Password: **demo123**")

def app_header():
    left, right = mobile_cols(2)
    with left:
        st.markdown(f'<div class="app-header">{SKULL_PIGGY_SVG}<div class="app-title">Budget + Storico + Simulatore 1M</div></div>', unsafe_allow_html=True)
        st.write(f"👋 Ciao **{st.session_state.username}**")
    with right:
        st.write("")
        if st.button("Esci", use_container_width=True):
            st.session_state.auth = False
            st.session_state.username = None
            st.rerun()

# ================== UTILS FINANZA ==================
def monthly_rate(annual_rate: float) -> float:
    return (1 + annual_rate) ** (1/12) - 1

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
    return amt if row["Frequenza"] == "Mensile" else amt / 12.0

def expand_competenza(df_hist: pd.DataFrame) -> pd.DataFrame:
    """Spalma ogni movimento su 'Ripartizione (mesi)' mesi a partire da Data (competenza)."""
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
                "Tipo": r["Tipo"],
                "Categoria": r["Categoria"],
                "Importo_spalmato": quota
            })
    return pd.DataFrame(rows)

# ================== PAGINE ==================
def budget_page():
    app_header()

    # ---- Categorie personalizzate ----
    card_start()
    st.subheader("📂 Categorie di spesa personalizzate")
    c1, c2 = mobile_cols(2)
    with c1:
        st.write(", ".join(st.session_state.categories))
        new_cat = st.text_input("Aggiungi una nuova categoria")
        if st.button("➕ Aggiungi categoria", use_container_width=True):
            name = new_cat.strip()
            if name and name not in st.session_state.categories:
                st.session_state.categories.append(name)
                if name not in st.session_state.targets_df["Categoria"].values:
                    st.session_state.targets_df = pd.concat([
                        st.session_state.targets_df,
                        pd.DataFrame([{"Categoria": name, "Target mensile (€)": 0.0}])
                    ], ignore_index=True)
                st.success(f"Categoria '{name}' aggiunta.")
            elif name in st.session_state.categories:
                st.warning("Categoria già presente.")
            else:
                st.warning("Inserisci un nome valido.")
    with c2:
        to_remove = st.multiselect("Rimuovi categorie", st.session_state.categories)
        if st.button("🗑️ Rimuovi selezionate", use_container_width=True):
            st.session_state.categories = [c for c in st.session_state.categories if c not in to_remove]
            st.session_state.targets_df = st.session_state.targets_df[~st.session_state.targets_df["Categoria"].isin(to_remove)]
            st.success("Categorie aggiornate.")
    card_end()

    # ---- Target mensili per categoria ----
    card_start()
    st.subheader("🎯 Target mensile per categoria (Spese)")
    st.session_state.targets_df = st.data_editor(
        st.session_state.targets_df.sort_values("Categoria"),
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Categoria": st.column_config.SelectboxColumn("Categoria", options=sorted(set(st.session_state.categories))),
            "Target mensile (€)": st.column_config.NumberColumn("Target mensile (€)", min_value=0.0, step=10.0)
        }
    )
    card_end()

    # ---- Budget ricorrente (per calcolo PAC) ----
    card_start()
    st.subheader("✏️ Budget ricorrente (per calcolo PAC suggerito)")
    colu1, colu2 = mobile_cols(2)
    with colu1:
        uploaded = st.file_uploader("Carica budget (CSV)", type=["csv"], key="budget_upl")
        if uploaded:
            try:
                df_up = pd.read_csv(uploaded)
                keep_cols = ["Tipo","Categoria","Importo","Frequenza"]
                if all(c in df_up.columns for c in keep_cols):
                    st.session_state.budget_df = df_up[keep_cols].copy()
                    st.success("Budget caricato.")
                else:
                    st.error("CSV non valido. Colonne richieste: Tipo, Categoria, Importo, Frequenza.")
            except Exception as e:
                st.error(f"Errore lettura CSV: {e}")
    with colu2:
        csv = st.session_state.budget_df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Scarica budget (CSV)", csv, file_name="budget.csv", mime="text/csv", use_container_width=True)

    edited = st.data_editor(
        st.session_state.budget_df,
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Tipo": st.column_config.SelectboxColumn("Tipo", options=["Entrata","Spesa"]),
            "Categoria": st.column_config.SelectboxColumn("Categoria", options=st.session_state.categories + ["Stipendio","Altre entrate"]),
            "Importo": st.column_config.NumberColumn("Importo", min_value=0, step=10),
            "Frequenza": st.column_config.SelectboxColumn("Frequenza", options=["Mensile","Annuale"]),
        }
    )
    st.session_state.budget_df = edited

    dfb = st.session_state.budget_df.copy()
    if not dfb.empty:
        dfb["Mensilizzato (€)"] = dfb.apply(monthly_from_row, axis=1)
        entrate_m = dfb.loc[dfb["Tipo"]=="Entrata","Mensilizzato (€)"].sum()
        spese_m = dfb.loc[dfb["Tipo"]=="Spesa","Mensilizzato (€)"].sum()
        cashflow_m = entrate_m - spese_m
    else:
        entrate_m = spese_m = cashflow_m = 0.0

    m1, m2, m3 = mobile_cols(3)
    m1.metric("Entrate mensili", f"€ {entrate_m:,.0f}".replace(",", "."))
    m2.metric("Spese mensili", f"€ {spese_m:,.0f}".replace(",", "."))
    m3.metric("Cash flow mensile (PAC suggerito)", f"€ {cashflow_m:,.0f}".replace(",", "."))
    st.session_state.pac_suggerito = max(cashflow_m, 0.0)

    if not dfb.empty:
        tabA, tabB = st.tabs(["📊 Bar Entrate/Spese mensili", "🍩 Donut spese per categoria"])
        with tabA:
            df_plot = dfb.copy()
            df_plot["Mensilizzato (€)"] = df_plot["Mensilizzato (€)"] * df_plot["Tipo"].map({"Entrata":1,"Spesa":-1})
            fig_bar = px.bar(
                df_plot, x="Categoria", y="Mensilizzato (€)", color="Tipo",
                color_discrete_sequence=COLOR_ES,
                title="Entrate (+) e Spese (−) mensili (budget ricorrente)"
            )
            st.plotly_chart(brand_fig(fig_bar), use_container_width=True)
        with tabB:
            df_spese = dfb[dfb["Tipo"]=="Spesa"].groupby("Categoria", as_index=False)["Mensilizzato (€)"].sum()
            if df_spese.empty:
                st.info("Aggiungi qualche **Spesa** per vedere il grafico.")
            else:
                fig_pie = px.pie(
                    df_spese, names="Categoria", values="Mensilizzato (€)", hole=0.4,
                    title="Distribuzione spese mensili per categoria (budget ricorrente)",
                    color_discrete_sequence=px.colors.sequential.Teal
                )
                st.plotly_chart(brand_fig(fig_pie), use_container_width=True)
    card_end()

    # ---- STORICO: CASSA vs COMPETENZA ----
    card_start()
    st.subheader("📜 Storico movimenti (Cassa / Competenza)")
    colh1, colh2 = mobile_cols(2)
    with colh1:
        uploaded_h = st.file_uploader("Carica storico (CSV)", type=["csv"], key="storico_upl")
        if uploaded_h:
            try:
                df_up = pd.read_csv(uploaded_h, parse_dates=["Data"])
                keep = ["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Note"]
                if "Ripartizione (mesi)" not in df_up.columns:
                    df_up["Ripartizione (mesi)"] = 1
                if all(c in df_up.columns for c in keep):
                    st.session_state.storico_df = df_up[keep].copy()
                    st.success("Storico caricato.")
                else:
                    st.error("CSV non valido. Colonne richieste: Data, Tipo, Categoria, Importo, Ripartizione (mesi), Note")
            except Exception as e:
                st.error(f"Errore lettura CSV: {e}")
    with colh2:
        csv_h = st.session_state.storico_df.to_csv(index=False, date_format="%Y-%m-%d").encode("utf-8")
        st.download_button("⬇️ Scarica storico (CSV)", csv_h, file_name="storico_movimenti.csv", mime="text/csv", use_container_width=True)

    df_edit = st.session_state.storico_df.copy()
    df_edit["Data"] = pd.to_datetime(df_edit["Data"], errors="coerce")
    df_edit["Mensile (€)"] = df_edit["Importo"]  # per cassa coincide
    df_edit["Anno"] = df_edit["Data"].dt.year
    df_edit["Mese"] = df_edit["Data"].dt.month
    col_order = ["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Mensile (€)","Anno","Mese","Note"]
    df_edit = df_edit[col_order]

    cat_options = st.session_state.categories + ["Stipendio","Altre entrate"]
    edited_hist = st.data_editor(
        df_edit,
        num_rows="dynamic",
        use_container_width=True,
        height=ui_height(),
        column_config={
            "Data": st.column_config.DateColumn("Data"),
            "Tipo": st.column_config.SelectboxColumn("Tipo", options=["Entrata","Spesa"]),
            "Categoria": st.column_config.SelectboxColumn("Categoria", options=sorted(set(cat_options))),
            "Importo": st.column_config.NumberColumn("Importo", min_value=0.0, step=10.0),
            "Ripartizione (mesi)": st.column_config.NumberColumn("Ripartizione (mesi)", min_value=1, step=1),
            "Mensile (€)": st.column_config.NumberColumn("Mensile (€)", disabled=True),
            "Anno": st.column_config.NumberColumn("Anno", disabled=True),
            "Mese": st.column_config.NumberColumn("Mese", disabled=True),
            "Note": st.column_config.TextColumn("Note"),
        }
    )
    st.session_state.storico_df = edited_hist[["Data","Tipo","Categoria","Importo","Ripartizione (mesi)","Note"]].copy()
    card_end()

    # ---- Riepiloghi, KPI e Grafici ----
    card_start()
    mode = st.radio("Modalità storico", ["Cassa","Competenza"], horizontal=True)
    dfh_base = st.session_state.storico_df.copy()
    dfh_base["Data"] = pd.to_datetime(dfh_base["Data"], errors="coerce")
    dfh_base = dfh_base.dropna(subset=["Data"])

    if mode == "Cassa":
        dfh = dfh_base.copy()
        dfh["Anno"] = dfh["Data"].dt.year
        dfh["Mese"] = dfh["Data"].dt.month
        dfh["Anno-Mese"] = dfh["Data"].dt.to_period("M").astype(str)
        dfh["Importo_effettivo"] = dfh["Importo"]
    else:
        df_exp = expand_competenza(dfh_base)
        if df_exp.empty:
            dfh = pd.DataFrame(columns=["Anno","Mese","Anno-Mese","Tipo","Categoria","Importo_effettivo"])
        else:
            df_exp["Anno-Mese"] = df_exp["Data_comp"].dt.to_period("M").astype(str)
            dfh = df_exp.rename(columns={"Importo_spalmato":"Importo_effettivo"})[["Anno","Mese","Anno-Mese","Tipo","Categoria","Importo_effettivo"]]

    # Filtri
    st.markdown("### 🔎 Filtri storico")
    colf1, colf2 = mobile_cols(2)
    with colf1:
        anni_disponibili = sorted(dfh["Anno"].dropna().unique().tolist()) if not dfh.empty else []
        default_idx = len(anni_disponibili)-1 if anni_disponibili else 0
        anno_sel = st.selectbox("Anno", options=["Tutti"] + anni_disponibili, index=default_idx+1 if anni_disponibili else 0)
    with colf2:
        tipi = ["Entrata","Spesa"]
        tipo_sel = st.multiselect("Tipologia", options=tipi, default=tipi)

    dff = dfh.copy()
    if anno_sel != "Tutti":
        dff = dff[dff["Anno"] == anno_sel]
    if tipo_sel:
        dff = dff[dff["Tipo"].isin(tipo_sel)]

    # KPI
    def agg_e_s(x):
        e = x.loc[x["Tipo"]=="Entrata","Importo_effettivo"].sum()
        s = x.loc[x["Tipo"]=="Spesa","Importo_effettivo"].sum()
        return e, s, e - s

    entrA, spA, margA = agg_e_s(dff)
    k1, k2, k3 = mobile_cols(3)
    k1.metric("Entrate (filtri)", f"€ {entrA:,.0f}".replace(",", "."))
    k2.metric("Spese (filtri)", f"€ {spA:,.0f}".replace(",", "."))
    k3.metric("Margine (filtri)", f"€ {margA:,.0f}".replace(",", "."))
    card_end()

    # Riepilogo Mensile
    card_start()
    st.subheader(f"📆 Riepilogo Mensile — {mode}")
    monthly = (
        dff.groupby(["Anno","Mese","Anno-Mese","Tipo"], as_index=False)["Importo_effettivo"].sum()
          .pivot_table(index=["Anno","Mese","Anno-Mese"], columns="Tipo", values="Importo_effettivo", fill_value=0)
          .reset_index()
          .rename_axis(None, axis=1)
    )
    for col in ["Entrata","Spesa"]:
        if col not in monthly.columns:
            monthly[col] = 0.0
    monthly["Margine"] = monthly["Entrata"] - monthly["Spesa"]
    st.dataframe(monthly.sort_values(["Anno","Mese"]), use_container_width=True, height=ui_height())

    fig_m = px.line(
        monthly.sort_values("Anno-Mese"),
        x="Anno-Mese", y=["Entrata","Spesa","Margine"],
        markers=True, title=f"Andamento mensile ({mode})",
        color_discrete_sequence=COLOR_ESM
    )
    st.plotly_chart(brand_fig(fig_m), use_container_width=True)
    card_end()

    # Riepilogo Annuale
    card_start()
    st.subheader(f"📅 Riepilogo Annuale — {mode}")
    annual = (
        dff.groupby(["Anno","Tipo"], as_index=False)["Importo_effettivo"].sum()
          .pivot_table(index=["Anno"], columns="Tipo", values="Importo_effettivo", fill_value=0)
          .reset_index()
          .rename_axis(None, axis=1)
    )
    for col in ["Entrata","Spesa"]:
        if col not in annual.columns:
            annual[col] = 0.0
    annual["Margine"] = annual["Entrata"] - annual["Spesa"]
    st.dataframe(annual.sort_values("Anno"), use_container_width=True, height=ui_height())

    fig_a = px.bar(
        annual.sort_values("Anno"),
        x="Anno", y=["Entrata","Spesa","Margine"],
        barmode="group", title=f"Confronto annuale ({mode})",
        color_discrete_sequence=COLOR_ESM
    )
    st.plotly_chart(brand_fig(fig_a), use_container_width=True)
    card_end()

    # Confronto Target vs Spese per categoria (mese scelto)
    card_start()
    st.subheader("🎯 Confronto Target vs Spese per categoria (mese selezionato)")
    mesi_disponibili = sorted(dff["Anno-Mese"].unique().tolist()) if not dff.empty else []
    sel_idx = len(mesi_disponibili)-1 if mesi_disponibili else 0
    mese_rif = st.selectbox("Seleziona Anno-Mese",
                            options=mesi_disponibili if mesi_disponibili else ["—"],
                            index=sel_idx if mesi_disponibili else 0)

    if mesi_disponibili:
        dff_mese = dff[dff["Anno-Mese"] == mese_rif]
        sp_cat = (
            dff_mese[dff_mese["Tipo"]=="Spesa"]
            .groupby("Categoria", as_index=False)["Importo_effettivo"].sum()
            .rename(columns={"Importo_effettivo":"Spesa mese (€)"})
        )
        tgt = st.session_state.targets_df.rename(columns={"Target mensile (€)":"Target (€)"})
        comp = pd.merge(tgt, sp_cat, on="Categoria", how="left").fillna({"Spesa mese (€)":0.0})
        comp["Scostamento (€)"] = comp["Spesa mese (€)"] - comp["Target (€)"]
        comp["Esito"] = np.where(comp["Scostamento (€)"]>0, "OVER", "OK")

        # Tabella interattiva
        st.dataframe(comp.sort_values("Scostamento (€)", ascending=False),
                     use_container_width=True, height=ui_height())

        # Badge estetici
        def _badge(esito):
            return f'<span class="badge {"badge-over" if esito=="OVER" else "badge-ok"}">{esito}</span>'
        comp_show = comp.copy()
        comp_show["Esito"] = comp_show["Esito"].apply(_badge)
        st.markdown("**Esito per categoria**")
        st.write(comp_show.to_html(escape=False, index=False), unsafe_allow_html=True)

        fig_comp = px.bar(
            comp, x="Categoria", y=["Spesa mese (€)","Target (€)"],
            barmode="group", title=f"Spese vs Target — {mese_rif} ({mode})",
            color_discrete_sequence=[BRAND["danger"], BRAND["primary"]]
        )
        st.plotly_chart(brand_fig(fig_comp), use_container_width=True)
    else:
        st.info("Nessun mese disponibile nei filtri correnti.")
    card_end()

def simulator_page():
    app_header()

    card_start()
    st.subheader("💶 Simulatore per raggiungere 1 Milione")
    st.caption("Capitale iniziale + PAC mensile, rendimento composto, inflazione e tasse. Integra il PAC dal tuo Budget.")
    card_end()

    pac_default = st.session_state.get("pac_suggerito", 1000.0)

    with st.sidebar:
        st.header("Parametri simulatore")
        pv = st.number_input("Capitale iniziale (€)", min_value=0, value=115_000, step=1_000)
        pmt = st.number_input("Versamento mensile (€)", min_value=0, value=int(pac_default), step=100)
        r_ann = st.slider("Rendimento annuo atteso (%)", 0.0, 20.0, 10.0, 0.5) / 100
        anni = st.slider("Durata (anni)", 1, 40, 20, 1)
        infl = st.slider("Inflazione media annua (%)", 0.0, 5.0, 2.0, 0.1) / 100
        tax = st.slider("Tasse su plusvalenza (%)", 0.0, 30.0, 26.0, 1.0) / 100

    df, anno_1m = simulate_growth(pv, pmt, r_ann, anni, infl, tax)

    card_start()
    c1, c2, c3, c4 = mobile_cols(4)
    val_finale_lordo = df.loc[df["Anno"] == anni, "Valore lordo (€)"].iloc[0]
    val_finale_netto = df.loc[df["Anno"] == anni, "Valore netto (€)"].iloc[0]
    val_reale_netto = df.loc[df["Anno"] == anni, "Valore reale netto (€)"].iloc[0]
    capitale_totale = pv + pmt * anni * 12

    c1.metric("Valore finale lordo", f"€ {val_finale_lordo:,.0f}".replace(",", "."))
    c2.metric("Valore finale netto (post-tasse)", f"€ {val_finale_netto:,.0f}".replace(",", "."))
    c3.metric("Valore reale netto (oggi)", f"€ {val_reale_netto:,.0f}".replace(",", "."))
    c4.metric("Capitale versato", f"€ {capitale_totale:,.0f}".replace(",", "."))
    card_end()

    card_start()
    if anno_1m is not None:
        st.success(f"🎉 Superi 1.000.000 € al **{anno_1m}° anno** (lordo).")
    else:
        st.info("Non superi 1.000.000 € entro l'orizzonte selezionato (lordo).")
    card_end()

    card_start()
    st.subheader("🎯 Obiettivo di risparmio")
    c_goal1, c_goal2, c_goal3 = mobile_cols(3)
    with c_goal1:
        target_fv = st.number_input("Obiettivo capitale (€)", min_value=0, value=1_000_000, step=50_000)
    with c_goal2:
        anni_goal = st.number_input("Anni per raggiungerlo", min_value=1, value=int(anni), step=1)
    with c_goal3:
        r_ann_goal = st.number_input("Rendimento annuo atteso (%)", min_value=0.0, value=float(r_ann*100), step=0.5) / 100

    pmt_req = required_monthly_pmt_for_goal(target_fv, pv, r_ann_goal, int(anni_goal))
    d_ok = pmt >= pmt_req
    delta = pmt - pmt_req

    g1, g2, g3 = mobile_cols(3)
    g1.metric("PAC richiesto", f"€ {pmt_req:,.0f}/mese".replace(",", "."))
    g2.metric("PAC attuale", f"€ {pmt:,.0f}/mese".replace(",", "."))
    if d_ok:
        g3.success(f"✅ Sei sopra di **€ {delta:,.0f}/mese**".replace(",", "."))
    else:
        g3.error(f"❌ Ti mancano **€ {abs(delta):,.0f}/mese**".replace(",", "."))
    card_end()

    tab1, tab2 = st.tabs(["📈 Grafico", "📋 Tabella"])
    with tab1:
        fig = px.line(
            df,
            x="Anno",
            y=["Valore lordo (€)", "Valore netto (€)", "Valore reale netto (€)"],
            labels={"value": "€", "variable": "Serie"},
            title="Crescita del capitale nel tempo",
            color_discrete_sequence=[BRAND["primary"], "#0ea5a6", "#64748b"],
        )
        fig.add_hline(y=500_000, line_dash="dot", annotation_text="500k", annotation_position="top left")
        fig.add_hline(y=750_000, line_dash="dot", annotation_text="750k", annotation_position="top left")
        fig.add_hline(y=1_000_000, line_dash="dot", annotation_text="1M", annotation_position="top left")
        st.plotly_chart(brand_fig(fig), use_container_width=True)

    with tab2:
        fmt_cols = ["Valore lordo (€)","Valore netto (€)","Capitale versato (€)","Tasse ipotetiche (€)","Valore reale lordo (€)","Valore reale netto (€)"]
        st.dataframe(
            df.style.format({c: "€ {:,.0f}".format for c in fmt_cols})
              .highlight_between(subset=["Valore lordo (€)"], left=1_000_000, right=10_000_000, color="#e6ffe6"),
            use_container_width=True,
            height=ui_height()
        )

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Scarica simulazione (CSV)", csv, file_name="simulazione_1M.csv", mime="text/csv", use_container_width=True)

# ================== ROUTER ==================
ensure_session()

if not st.session_state.auth:
    login_view()
else:
    page = st.sidebar.radio("Pagine", ["🧾 Budget + Storico", "📈 Simulatore"])
    if page == "🧾 Budget + Storico":
        budget_page()
    else:
        simulator_page()



>>>>>>> 3c9d4ab5c22510689a76ef306626f2f27e7cbaec
