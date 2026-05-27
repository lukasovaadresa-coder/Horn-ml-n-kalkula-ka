import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(layout="wide", page_title="Komunitní Družstvo - Kalkulačka")

st.title("🏗️ Finanční kalkulačka komunitního bydlení")
st.write("Modelování scénářů, fází realizace a splácení dluhů měsíc po měsíci.")

# --- SIDEBAR: VSTUPNÍ PARAMETRY ---
st.sidebar.header("💰 Počáteční kapitál a dům")
pocatecni_kapital = st.sidebar.number_input("Počáteční vlastní kapitál (Kč)", value=4000000, step=500000)
cena_1_poloviny = st.sidebar.number_input("Nákup 1. poloviny domu (Kč)", value=7000000, step=500000)

st.sidebar.subheader("🔄 Druhá polovina domu (7 mil. Kč)")
cast_do_kapitalu = st.sidebar.number_input("Část, která zůstane jako dlouhodobá půjčka (Kč)", value=3000000, step=500000)
cast_k_vyplaceni = st.sidebar.number_input("Část k postupnému splacení (Kč)", value=4000000, step=500000)
urok_vyplaceni = st.sidebar.slider("Úrok pro splácenou část (% p.a.)", 0.0, 10.0, 4.0, 0.5)
odklad_vyplaceni = st.sidebar.number_input("Odklad splácení této části (měsíců)", value=12, step=1)
mesicni_splatka_clena = st.sidebar.number_input("Měsíční úmora jistiny (Kč/měsíc)", value=60000, step=5000)

# --- DEFINICE TŘÍD ---
class Pujcka:
    def __init__(self, jmeno, jistina, urok_pa, start_mesic, typ_splaceni, odklad=0, fixni_splatka=0):
        self.jmeno = jmeno
        self.jistina = jistina
        self.aktualni_dluh = jistina
        self.urok_pm = (urok_pa / 100) / 12
        self.start_mesic = start_mesic
        self.typ_splaceni = typ_splaceni
        self.odklad = odklad
        self.fixni_splatka = fixni_splatka

    def aktualizuj_a_spocti_platbu(self, aktualni_mesic):
        if aktualni_mesic < self.start_mesic:
            return 0, 0
        
        urok = self.aktualni_dluh * self.urok_pm
        splatka_jistiny = 0

        if self.typ_splaceni == 'odklad' and aktualni_mesic >= (self.start_mesic + self.odklad):
            if self.fixni_splatka > 0:
                splatka_jistiny = min(self.fixni_splatka, self.aktualni_dluh)
            else:
                splatka_jistiny = min(self.jistina / 60, self.aktualni_dluh)

        self.aktualni_dluh -= splatka_jistiny
        return urok, splatka_jistiny

class FazeProjektu:
    def __init__(self, nazev, start, konec, najmy, opex, capex):
        self.nazev = nazev
        self.start_mesic = start
        self.konec_mesic = konec
        self.najmy = najmy
        self.opex = opex
        self.capex = capex

# --- DYNAMICKÉ NASTAVENÍ FÁZÍ ---
st.header("📅 Fáze projektu a rekonstrukce")
col1, col2 = st.columns(2)

with col1:
    st.subheader("Fáze 1: Nákup a rozjezd")
    f1_delka = st.slider("Doba trvání Fáze 1 (měsíce)", 1, 12, 6)
    f1_najmy = st.number_input("Nájmy ve Fázi 1 (celkem Kč/měsíc)", value=40000)
    f1_opex = st.number_input("Provozní režie Fáze 1 (Kč/měsíc)", value=15000)
    f1_capex = st.number_input("Okamžitá rekonstrukce ve Fázi 1 (Kč)", value=500000)

with col2:
    st.subheader("Fáze 2: Hotové první byty")
    f2_najmy = st.number_input("Nájmy ve Fázi 2 (nárůst o nové členy Kč/měsíc)", value=120000)
    f2_opex = st.number_input("Provozní režie Fáze 2 (Kč/měsíc)", value=30000)
    f2_capex = st.number_input("Investice do další fázé rekonstrukce (Kč)", value=1500000)

# --- INICIALIZACE STRUKTURY PRO SIMULACI ---
pujcky = [
    Pujcka("Zakládající člen A (Dlouhodobá)", jistina=2000000, urok_pa=3.0, start_mesic=1, typ_splaceni="neurcita"),
    Pujcka("Zakládající člen B (Dlouhodobá)", jistina=1500000, urok_pa=3.0, start_mesic=1, typ_splaceni="neurcita"),
    Pujcka("Původní majitel - Dlouhodobý vklad", jistina=cast_do_kapitalu, urok_pa=2.5, start_mesic=1, typ_splaceni="neurcita"),
    Pujcka("Původní majitel - Splácená část", jistina=cast_k_vyplaceni, urok_pa=urok_vyplaceni, start_mesic=1, typ_splaceni="odklad", odklad=odklad_vyplaceni, fixni_splatka=mesicni_splatka_clena)
]

faze = [
    FazeProjektu("1. Nákup a rozjezd", 1, f1_delka, f1_najmy, f1_opex, f1_capex + cena_1_poloviny),
    FazeProjektu("2. Provoz a rekonstrukce", f1_delka + 1, 60, f2_najmy, f2_opex, f2_capex)
]

# --- VÝPOČETNÍ JÁDRO ---
# --- VÝPOČETNÍ JÁDRO ---
cashflow = pocatecni_kapital
historie = []

for mesic in range(1, 61):
    aktualni_faze = next((f for f in faze if f.start_mesic <= mesic <= f.konec_mesic), faze[-1])
    
    prijmy_najem = aktualni_faze.najmy
    
    if mesic != 1: 
        nove_pujcky = sum(p.jistina for p in pujcky if p.start_mesic == mesic)
    else:
        # V 1. měsíci přičteme všechny startovní půjčky do kapitálu
        nove_pujcky = sum(p.jistina for p in pujcky)
        
    celkove_prijmy = prijmy_najem + (nove_pujcky if mesic == 1 else 0)
    
    provozni_vydaje = aktualni_faze.opex
    rekonstrukce_capex = aktualni_faze.capex if mesic == aktualni_faze.start_mesic else 0
    
    celkove_uroky = 0
    celkove_splatky_jistin = 0
    for p in pujcky:
        u, s = p.aktualizuj_a_spocti_platbu(mesic)
        celkove_uroky += u
        celkove_splatky_jistin += s
        
    celkove_vydaje = provozni_vydaje + rekonstrukce_capex + celkove_uroky + celkove_splatky_jistin
    
    pocatecni_stav = cashflow
    cashflow += (celkove_prijmy - celkove_vydaje)
    celkovy_dluh = sum(p.aktualni_dluh for p in pujcky)
    
    # Bezpečné uložení do historie bez složitých podmínek
    historie.append({
        "Měsíc": mesic,
        "Fáze": aktualni_faze.nazev,
        "Počáteční Cashflow": pocatecni_stav,
        "Příjmy z nájmů": prijmy_najem,
        "Konečné Cashflow": cashflow,
        "Celkový Dluh": celkovy_dluh,
        "Zaplacené Úroky": celkove_uroky,
        "Splacené Jistiny": celkove_splatky_jistin
    })

df = pd.DataFrame(historie)

# --- VIZUALIZACE A VÝSTUPY ---
st.header("📊 Výsledky simulace")

m1, m2, m3 = st.columns(3)
m1.metric("Konečný volný kapitál (Měsíc 60)", f"{int(cashflow):,} Kč")
m2.metric("Zůstatek dluhu družstva", f"{int(df['Celkový Dluh'].iloc[-1]):,} Kč")
m3.metric("Minimální bod cashflow", f"{int(df['Konečné Cashflow'].min()):,} Kč", 
          delta="POZOR NA MINUS!" if df['Konečné Cashflow'].min() < 0 else "V normě", delta_color="inverse")

fig = px.line(df, x="Měsíc", y=["Konečné Cashflow", "Celkový Dluh"], 
              title="Vývoj hotovosti a celkového dluhu družstva v čase",
              labels={"value": "Částka v Kč", "variable": "Ukazatel"})
st.plotly_chart(fig, use_container_width=True)

st.subheader("📋 Měsíční finanční přehled (Prvních 24 měsíců)")
st.dataframe(df.head(24).style.format({
    "Počáteční Cashflow": "{:,.0f} Kč",
    "Příjmy z nájmů": "{:,.0f} Kč",
    "Konečné Cashflow": "{:,.0f} Kč",
    "Celkový Dluh": "{:,.0f} Kč",
    "Zaplacené Úroky": "{:,.0f} Kč",
    "Splacené Jistiny": "{:,.0f} Kč"
}))
