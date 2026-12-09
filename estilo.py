"""Estilo visual de la app (CSS, colores del logo, tarjetas) e ícono."""
import base64
import streamlit as st
from comun import (
    APP_DIR,
)


ICONO_APP = APP_DIR / "IconoPetratti.png"


def _imagen_base64(ruta):
    try:
        return base64.b64encode(ruta.read_bytes()).decode()
    except Exception:
        return ""


ICONO_B64 = _imagen_base64(ICONO_APP)


def aplicar_estilo():
    st.markdown("""
<style>
:root {
    --ef-primario: #0f7c7e;
    --ef-primario-osc: #0b5f61;
    --ef-verde: #8db52a;
    --ef-fondo: #f4f7f6;
    --ef-borde: #dbe5e3;
    --ef-texto: #17302f;
    --ef-suave: #5a6f6d;
}
[data-testid="stAppViewContainer"] { background: var(--ef-fondo); }
[data-testid="stHeader"] { background: rgba(0, 0, 0, 0); }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
.block-container { padding-top: 1.2rem; padding-bottom: 2.5rem; max-width: 1280px; }
h1, h2, h3, h4 { color: var(--ef-texto); letter-spacing: -0.01em; }
h3 { font-size: 1.2rem !important; }
h4 { font-size: 1.02rem !important; color: var(--ef-suave) !important; }

/* Tarjetas: los contenedores con borde de la app */
[class*="st-key-tarjeta_"], [class*="st-key-barra_"] {
    background: #ffffff;
    border-radius: 14px !important;
    border-color: var(--ef-borde) !important;
    box-shadow: 0 1px 2px rgba(23, 48, 47, 0.04);
}

/* Botones y campos */
.stButton > button, .stDownloadButton > button, [data-testid="stPopover"] button {
    border-radius: 10px;
    min-height: 2.6rem;
    font-weight: 600;
}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
    background: var(--ef-primario);
    border-color: var(--ef-primario);
}
.stButton > button[kind="primary"]:hover { background: var(--ef-primario-osc); border-color: var(--ef-primario-osc); }
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] { border-radius: 10px !important; }

/* Solapas */
[data-testid="stTabs"] [role="tablist"] { gap: 8px; border-bottom: 2px solid var(--ef-borde); }
[data-testid="stTabs"] [role="tab"] { padding: 12px 16px; }
[data-testid="stTabs"] [role="tab"] p { font-size: 17px; font-weight: 700; color: var(--ef-suave); }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p { color: var(--ef-primario); }
[data-testid="stTabs"] [role="tab"]:hover p { color: var(--ef-primario-osc); }
[data-baseweb="tab-highlight"] { height: 3px; background-color: var(--ef-primario); }
@media (max-width: 640px) { [data-testid="stTabs"] [role="tab"] p { font-size: 15px; } }

/* Encabezado con la marca */
.ef-banda {
    background: var(--ef-primario);
    color: #fff;
    border-radius: 14px;
    padding: 14px 20px;
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    margin-bottom: 0.6rem;
}
.ef-marca { display: flex; align-items: center; gap: 12px; }
.ef-marca img { width: 44px; height: 44px; border-radius: 12px; background: #fff; padding: 4px; }
.ef-marca .ef-nombre { font-size: 19px; font-weight: 700; line-height: 1.2; }
.ef-marca .ef-sub { font-size: 13px; opacity: 0.85; }
.ef-by { font-size: 12px; opacity: 0.75; }

/* Encabezado del paciente */
.ef-ruta { font-size: 13px; color: var(--ef-suave); }
.ef-paciente { font-size: 30px; font-weight: 700; color: var(--ef-texto); margin: 2px 0 8px; line-height: 1.15; }
.ef-chips { display: flex; flex-wrap: wrap; gap: 8px; }
.ef-chip { background: #fff; border: 1px solid var(--ef-borde); border-radius: 99px; padding: 4px 11px; font-size: 13px; color: var(--ef-texto); }

/* Indicadores */
.ef-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 12px; margin: 6px 0 4px; }
.ef-kpi { background: #fff; border: 1px solid var(--ef-borde); border-radius: 14px; padding: 14px 16px; }
.ef-kpi .t { font-size: 12.5px; color: var(--ef-suave); }
.ef-kpi .v { font-size: 26px; font-weight: 700; color: var(--ef-texto); margin-top: 2px; line-height: 1.2; }
.ef-kpi .v.chico { font-size: 17px; line-height: 1.3; margin-top: 6px; }
.ef-kpi .d { font-size: 13px; color: var(--ef-suave); margin-top: 2px; }
.ef-kpi .d.bien { color: #4d7a12; font-weight: 600; }
.ef-kpi .d.ojo { color: #a4520f; font-weight: 600; }

/* Ingreso */
.ef-login { text-align: center; margin: 6vh 0 18px; }
.ef-login img { width: 84px; height: 84px; border-radius: 20px; }
[data-testid="stForm"] { background: #ffffff; border-radius: 14px; border-color: var(--ef-borde); }
.ef-login .n { font-size: 24px; font-weight: 700; color: var(--ef-texto); margin-top: 8px; }
.ef-login .s { font-size: 14px; color: var(--ef-suave); }

.result-card { padding: 14px 16px; border-radius: 12px; font-size: 18px; font-weight: 700; margin-top: 8px; margin-bottom: 10px; }
.motivo-box { background: #ffffff; border: 1px solid var(--ef-borde); border-radius: 12px; padding: 12px 14px; margin-bottom: 12px; }
.reco-box { background: #f1f7e6; border: 1px solid #d6e6b5; border-radius: 12px; padding: 12px 14px; margin-bottom: 14px; }


/* Campos: ancho razonable y menos aire entre renglones dentro de las tarjetas */
[class*="st-key-tarjeta_"] :is([data-testid="stNumberInput"], [data-testid="stDateInput"], [data-testid="stSelectbox"], [data-testid="stTextInput"]) { max-width: 460px; }
[class*="st-key-tarjeta_"] [data-testid="stVerticalBlock"] { gap: 0.7rem; }
[class*="st-key-tarjeta_"] [data-testid="stMarkdownContainer"] p { margin-bottom: 0.2rem; }
[class*="st-key-tarjeta_"] { padding: 18px 20px !important; }

/* Datos calculados (resultados) */
.ef-datos { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 10px; margin: 4px 0 6px; }
.ef-dato { background: var(--ef-fondo); border: 1px solid var(--ef-borde); border-radius: 10px; padding: 9px 12px; }
.ef-dato .t { font-size: 12px; color: var(--ef-suave); }
.ef-dato .v { font-size: 15px; font-weight: 700; color: var(--ef-texto); }
.ef-dato .d { font-size: 12.5px; color: var(--ef-suave); }

/* Tablas de historial: tarjeta blanca, encabezado marcado, renglones con línea */
[class*="st-key-tabla_historial_"] { background: #fff; border: 1px solid var(--ef-borde); border-radius: 14px; padding: 4px 8px 8px; gap: 0 !important; }
[class*="st-key-tabla_historial_"] [data-testid="stHorizontalBlock"] { border-bottom: 1px solid #edf2f1; padding: 6px 10px; align-items: center; gap: 0.6rem; }
[class*="st-key-tabla_historial_"] [data-testid="stHorizontalBlock"]:has(strong) { background: #eaf3f2; border-radius: 10px; border-bottom: 0; margin: 4px 0 2px; }
[class*="st-key-tabla_historial_"] [data-testid="stHorizontalBlock"]:has(strong) p { font-size: 13px; color: var(--ef-primario-osc); }
[class*="st-key-tabla_historial_"] [data-testid="stMarkdownContainer"] p { margin: 0; }
[class*="st-key-tabla_historial_"] .stButton > button { min-height: 2rem; padding: 0 0.55rem; border: 1px solid transparent; background: transparent; }
[class*="st-key-tabla_historial_"] .stButton > button:hover { border-color: #e7b7ad; background: #fbeeea; }
[class*="st-key-confirmar_borrar_"] .stButton > button { min-height: 2.3rem; padding: 0 1rem; border: 1px solid var(--ef-borde); background: #fff; }
[class*="st-key-confirmar_borrar_"] .stButton > button[kind="primary"] { background: #b3412f; border-color: #b3412f; color: #fff; }
[class*="st-key-confirmar_borrar_"] .stButton > button[kind="primary"]:hover { background: #963524; }
[class*="st-key-confirmar_borrar_"] [data-testid="stHorizontalBlock"] { border-bottom: 0; padding: 0; }

/* Gráficos y tablas de datos en tarjeta */
[data-testid="stFullScreenFrame"]:has([data-testid="stVegaLiteChart"]) { background: #fff; border: 1px solid var(--ef-borde); border-radius: 14px; padding: 14px 16px 6px; }
[data-testid="stDataFrame"] { background: #fff; border-radius: 12px; }

@media (max-width: 640px) {
    .ef-banda { padding: 12px 14px; }
    .ef-paciente { font-size: 24px; }
    .ef-kpi .v { font-size: 22px; }
}

/* ---------- Telefonos ----------
   Las tablas de historial tienen hasta ocho columnas. Streamlit las apila en
   pantallas angostas y cada registro queda como una lista de numeros sueltos,
   sin encabezado que diga que es cada uno. Acá se mantienen en fila y el
   contenedor scrollea en horizontal, con lo que el encabezado y los datos se
   desplazan juntos. */
@media (max-width: 640px) {
    [class*="st-key-tabla_historial_"] {
        overflow-x: auto;
        padding-bottom: 6px;
    }

    [class*="st-key-tabla_historial_"] [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap;
        min-width: 700px;
        gap: 0.4rem;
    }

    [class*="st-key-tabla_historial_"] [data-testid="stColumn"] {
        min-width: 0;
    }

    /* El titulo entra en una sola linea en vez de partirse en dos. */
    h1 {
        font-size: 1.9rem !important;
    }
}

</style>
""", unsafe_allow_html=True)
