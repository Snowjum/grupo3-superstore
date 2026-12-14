# Proyecto Final · ADM-3083 Herramientas y Visualización · Grupo 3
# Caso A · Superstore: ¿en qué zonas y en qué productos los descuentos le están quitando rentabilidad?

import textwrap
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# =============================================================================================
# CONSTANTES
# =============================================================================================

# paleta al estilo de Knaflic (p. 117-121): gris para el contexto, naranja para el problema y azul para la
# solución. Cada color tiene un solo significado en toda la app (naranja y azul también sirven a daltónicos)
NARANJA = "#C2410C"        # pierde dinero o empeora: lo que hay que corregir
NARANJA_CLARO = "#EBA585"  # pérdida pequeña en los mapas
AZUL = "#0F4C81"           # la propuesta (el tope) y lo que mejora
GRIS_OSCURO = "#8A949E"    # contexto a distinguir (ventas sin descuento) y ganancias altas en los mapas
GRIS = "#C5CBD3"        # todo lo demás
GRIS_TEXTO = "#5F6B76"  # ejes, notas y fuentes
TINTA = "#1F2933"       # títulos

# los 12 niveles de descuento, agrupados en tres tramos
TRAMOS = ["Sin descuento", "10% a 20%", "30% o más"]
COLOR_TRAMO = {"Sin descuento": GRIS_OSCURO, "10% a 20%": GRIS, "30% o más": NARANJA}

# escala del mapa y del mapa de calor, con un salto en 0%: toda pérdida se ve naranja, aunque sea pequeña;
# las ganancias van de gris muy claro a gris medio (no oscuro), para que no le quiten la atención a las pérdidas
ESCALA_MARGEN = [[0, NARANJA], [0.4999, NARANJA_CLARO], [0.5, "#EEF1F4"], [1, GRIS_OSCURO]]

# sin barra de herramientas; la rueda del mouse baja la página en vez de hacer zoom
CONFIG_GRAFICO = {"displayModeBar": False, "scrollZoom": False}

# Plotly necesita el código de dos letras para dibujar el mapa
CODIGOS_ESTADO = {
    "Alabama": "AL", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
    "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA",
    "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY",
    "Louisiana": "LA", "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI",
    "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE",
    "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
    "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA",
    "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}

# junto a este .py, sin importar desde dónde se corra
RUTA_CSV = Path(__file__).parent / "superstore.csv"


# =============================================================================================
# CONFIGURACIÓN DE LA PÁGINA Y ESTILO
# =============================================================================================

st.set_page_config(
    page_title="Superstore · Descuentos y rentabilidad",
    page_icon=":material/storefront:",
    layout="wide",
)

# letra Inter en toda la app (sin internet, se usa la del sistema)
st.markdown(
    "<style>@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');"
    "html, body, h1, h2, h3, h4, h5, h6, p, li, label, button, input, [data-testid='stMetricValue'],"
    "[data-testid='stMarkdownContainer'] {font-family: 'Inter', sans-serif !important;}"
    # cifras de las tarjetas más chicas, para que no se corten
    "[data-testid='stMetricValue'] {font-size: 2rem !important;}"
    # pestañas: barra gris a todo el ancho; la activa, rellena de azul
    "[data-testid='stTabs'] [role='tablist'] {width: 100%; gap: 4px; padding: 4px; background: #F4F6F8;"
    " border: 1px solid #E3E7EB; border-radius: 8px;}"
    "[data-testid='stTab'] {flex: 1 1 auto; justify-content: center; padding: 10px 12px; border-radius: 6px;"
    " color: #5F6B76; transition: background 0.15s;}"
    "[data-testid='stTab'] p {color: inherit; font-weight: 600; white-space: nowrap;}"
    "[data-testid='stTab']:hover {background: #E3E7EB; color: #1F2933;}"
    "[data-testid='stTab'][aria-selected='true'] {background: #0F4C81; color: #FFFFFF;}"
    # sin la línea de Streamlit bajo la pestaña activa: el relleno ya la marca
    "[data-testid='stTabs'] .react-aria-SelectionIndicator {display: none;}</style>",
    unsafe_allow_html=True,
)

# respaldo del tema: los colores de los filtros y de las flechas vienen de .streamlit/config.toml. Si la app se
# corre sin ese archivo (por ejemplo, solo con el .py y el CSV), Streamlit usaría su rojo y verde por defecto;
# en ese caso se aplica la misma paleta con CSS. Con el archivo presente, este bloque no hace nada
if st.get_option("theme.primaryColor") is None:
    st.markdown(
        "<style>"
        # sin el botón "Deploy": el gerente ve solo el tablero
        "[data-testid='stAppDeployButton'] {display: none !important;}"
        # chips de regiones, puntos y cifras de los sliders, opción elegida y línea de la pestaña activa
        f"[data-baseweb='tag'] {{background-color: {AZUL} !important;}}"
        f"[data-testid='stSlider'] [role='slider'] {{background-color: {AZUL} !important;}}"
        f"[data-testid='stSliderThumbValue'], [data-testid='stSliderThumbValue'] p {{color: {AZUL} !important;}}"
        f"[data-testid='stRadio'] label:has(input:checked) > div:first-child {{background-color: {AZUL} !important;}}"
        f"[data-testid='tab-highlight'], [data-baseweb='tab-highlight'] {{background-color: {AZUL} !important;}}"
        # la barra del slider se pinta con un degradado que Streamlit calcula; este filtro convierte su rojo
        # (#FF4B4B) en nuestro azul (#0F4C81) y deja casi igual la parte gris
        "[data-testid='stSlider'] [data-baseweb='slider'] > div > div > div:empty:not([role])"
        " {filter: hue-rotate(215deg) saturate(0.95) brightness(0.59);}"
        # flechas de las tarjetas: azul si mejora, naranja si empeora (como en config.toml)
        "[data-testid='stMetricDelta']:has([data-testid='stMetricDeltaIcon-Up'])"
        " {color: #07233B !important; background-color: rgba(15, 76, 129, 0.1) !important;}"
        "[data-testid='stMetricDelta']:has([data-testid='stMetricDeltaIcon-Down'])"
        " {color: #782708 !important; background-color: rgba(194, 65, 12, 0.1) !important;}"
        "[data-testid='stMetricDelta'] svg, [data-testid='stMetricDelta'] p {color: inherit !important; fill: currentColor;}"
        # cifra de las tarjetas, fondo de la barra lateral y color del texto
        "[data-testid='stMetricValue'] {font-weight: 600 !important;}"
        "[data-testid='stSidebar'] {background-color: #F4F6F8 !important;}"
        f"[data-testid='stAppViewContainer'] {{color: {TINTA};}}"
        "</style>",
        unsafe_allow_html=True,
    )


# =============================================================================================
# FUNCIONES DE FORMATO (cifras y textos)
# =============================================================================================

# dólares con el signo adelante: -$135,364
def dinero(valor):
    signo = "-" if valor < 0 else ""
    return f"{signo}${abs(valor):,.0f}"


# formato corto para las tarjetas: $2.30 M, $286 mil
def dinero_corto(valor):
    signo = "-" if valor < 0 else ""
    v = abs(valor)
    if v >= 1_000_000:
        return f"{signo}${v / 1_000_000:.2f} M"
    if v >= 10_000:
        return f"{signo}${v / 1_000:.0f} mil"
    return f"{signo}${v:,.0f}"


def pct_mini(v):
    return f"{v:.1f}%"


# dólares para frases "$X de cada $100": sin decimales, pero nunca "$0" cuando sí hay pérdida o ganancia
def de_cada_100(valor):
    return "menos de $1" if abs(valor) < 0.5 else f"${abs(valor):.0f}"


# Streamlit lee "$" como fórmula matemática; "\$" lo muestra como signo de dólar
def texto_md(texto):
    return texto.replace("$", r"\$")


# une una lista de nombres en español: "A, B y C"
def unir(nombres):
    nombres = list(nombres)
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]


def plural(cantidad, singular, en_plural):
    return singular if cantidad == 1 else en_plural


def pierde_o_gana(valor):
    return "pierde" if valor < 0 else "gana"


# =============================================================================================
# FUNCIONES DE CÁLCULO
# =============================================================================================

# el csv se lee una sola vez, no en cada clic
@st.cache_data
def cargar_datos():
    # el archivo no está en UTF-8
    df = pd.read_csv(RUTA_CSV, encoding="latin-1")

    # una fila viene repetida (solo cambia Row ID): se deja una
    columnas_sin_id = [c for c in df.columns if c != "Row ID"]
    df = df.drop_duplicates(subset=columnas_sin_id)

    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
    df["anio"] = df["Order Date"].dt.year

    # margen de cada línea, en %
    df["margen"] = df["Profit"] / df["Sales"] * 100                 #type: ignore

    # desde 30% de descuento casi toda venta deja pérdida
    df["descuento_alto"] = df["Discount"] >= 0.3

    df["tramo"] = pd.cut(df["Discount"], bins=[-0.01, 0, 0.299, 1], labels=TRAMOS)
    return df


# una fila por grupo: líneas de venta, ventas, utilidad y margen
# (se suma primero y se divide después, para no promediar porcentajes)
def resumir(datos, por, **otras):
    tabla = datos.groupby(por, observed=False).agg(
        filas=("Sales", "size"), ventas=("Sales", "sum"), utilidad=("Profit", "sum"), **otras,
    )
    tabla["margen"] = tabla["utilidad"] / tabla["ventas"] * 100
    return tabla


# utilidad de cada línea si ningún descuento pudiera pasar del tope
def simular_tope(datos, tope):
    # precio de lista: lo que se habría cobrado sin descuento
    lista = datos["Sales"] / (1 - datos["Discount"])
    # el costo no cambia con el descuento
    costo = datos["Sales"] - datos["Profit"]
    descuento_nuevo = datos["Discount"].clip(upper=tope)
    venta_nueva = lista * (1 - descuento_nuevo)
    return venta_nueva, venta_nueva - costo


# =============================================================================================
# FUNCIONES DE GRÁFICOS
# =============================================================================================

# Plotly no parte los títulos solo: se cortan según el ancho del gráfico
def partir_encabezado(titulo, subtitulo, ancho=1.0):
    # (ancho=0.6 para la columna grande y 0.4 para la chica)
    lineas_titulo = textwrap.wrap(titulo.replace("<br>", " "), int(72 * ancho))
    lineas_sub = textwrap.wrap(subtitulo.replace("<br>", " "), int(120 * ancho))
    return lineas_titulo, lineas_sub


def aplicar_estilo(fig, titulo, subtitulo, alto=440, ancho=1.0, min_lineas_titulo=1, min_lineas_sub=1):
    lineas_titulo, lineas_sub = partir_encabezado(titulo, subtitulo, ancho)

    # líneas vacías al final, para alinear dos gráficos lado a lado
    lineas_titulo += [""] * (min_lineas_titulo - len(lineas_titulo))
    lineas_sub += [""] * (min_lineas_sub - len(lineas_sub))
    titulo = "<br>".join(lineas_titulo)
    subtitulo = "<br>".join(lineas_sub)

    estilo_sub = f"font-size:13px;font-weight:400;font-family:Inter, sans-serif;color:{GRIS_TEXTO}"
    subtitulo_html = "<br>".join(f"<span style='{estilo_sub}'>{linea}</span>" for linea in subtitulo.split("<br>"))

    fig.update_layout(
        title=dict(
            text=f"{titulo}<br>{subtitulo_html}",
            x=0, xanchor="left", font=dict(family="Inter, sans-serif", size=19, color=TINTA, weight=600),
            # si el título tiene varias líneas, crece hacia abajo
            yref="container", y=1, yanchor="top", pad=dict(t=28),
        ),
        font=dict(family="Inter, sans-serif", size=13, color=GRIS_TEXTO),
        plot_bgcolor="white", paper_bgcolor="white",
        height=alto,
        margin=dict(l=10, r=10, b=40, t=46 + 30 * (titulo.count("<br>") + 1) + 28 * (subtitulo.count("<br>") + 1)),
        showlegend=False,
        hoverlabel=dict(bgcolor="white", font_family="Inter, sans-serif"),
    )

    fig.update_xaxes(showgrid=False, zeroline=False, linecolor=GRIS, ticks="", automargin=True)
    fig.update_yaxes(showgrid=False, zeroline=False, automargin=True)
    return fig


# naranja si pierde dinero, gris si gana
def color_por_signo(valores):
    return [NARANJA if v < 0 else GRIS for v in valores]


def linea_cero(fig, vertical=False):
    if vertical:
        fig.add_vline(x=0, line_color=GRIS_TEXTO, line_width=1)
    else:
        fig.add_hline(y=0, line_color=GRIS_TEXTO, line_width=1)


# clicable=True devuelve el clic del usuario; donde: la columna en que va el gráfico
def mostrar(fig, clave, clicable=False, donde=st):
    extra = dict(on_select="rerun", selection_mode="points") if clicable else {}
    return donde.plotly_chart(fig, theme=None, config=CONFIG_GRAFICO, key=clave, **extra)


# en Plotly (no la de st.metric) para mostrar la cifra con formato al pasar el mouse
def mini_grafica(serie, formato):
    if len(serie) < 2:
        return None

    # línea gris: es contexto. El color va solo en la flecha de la tarjeta (azul si mejora, naranja si empeora),
    # así cuatro líneas de color no compiten con los gráficos de abajo
    anios_serie = serie.index.astype(int).tolist()

    fig = go.Figure(go.Scatter(
        x=anios_serie, y=serie.tolist(), mode="lines", line=dict(color=GRIS_TEXTO, width=2),
        customdata=[formato(v) for v in serie], hovertemplate="%{x}: %{customdata}<extra></extra>",
    ))
    fig.update_layout(
        height=100, margin=dict(l=16, r=16, t=4, b=22), plot_bgcolor="white", paper_bgcolor="white",
        showlegend=False, dragmode=False, hovermode="closest",
        hoverlabel=dict(bgcolor="white", bordercolor=GRIS, font=dict(family="Inter, sans-serif", size=13, color=TINTA)),
    )

    fig.update_xaxes(
        tickvals=[anios_serie[0], anios_serie[-1]], tickfont=dict(size=11, color=GRIS_TEXTO),
        showgrid=False, zeroline=False, showline=False, ticks="", fixedrange=True,
        showspikes=False,
    )
    fig.update_yaxes(visible=False, fixedrange=True)
    return fig


# usa `comparacion`, definida en la sección de métricas
def tarjeta(titulo, valor, serie, formato, cambio, ayuda):
    # borde en el contenedor para que la cifra y la mini gráfica queden juntas
    with st.container(border=True, height="stretch"):
        st.metric(titulo, valor, delta=cambio, delta_description=comparacion, help=ayuda)
        fig = mini_grafica(serie, formato)
        if fig is not None:
            mostrar(fig, f"mini_{titulo}")


# =============================================================================================
# FUNCIONES DE INTERFAZ (textos repetidos y clics)
# =============================================================================================

# abierta al inicio: el proyecto pide que cada pestaña explique cómo leerla; el gerente puede cerrarla
def como_leer(texto):
    with st.expander("Cómo leer estos gráficos", icon=":material/help:", expanded=True):
        st.markdown(texto_md(texto))


def encabezado_detalle(nombre, instruccion):
    st.markdown(
        f"##### :material/touch_app: Detalle de **{nombre}** "
        f"<span style='font-size:0.8rem;color:{GRIS_TEXTO};font-weight:400'>"
        f"· {instruccion}</span>",
        unsafe_allow_html=True,
    )


# devuelve lo elegido solo si el clic es nuevo: entre dos gráficos clicables, gana el más reciente
def clic_nuevo(evento, clave, leer):
    puntos = evento.selection.points if evento and evento.selection else []
    valor = leer(puntos[0]) if puntos else None
    if valor != st.session_state.get(clave):
        st.session_state[clave] = valor
        return valor
    return None


# sin clic, o si lo elegido ya no está con estos filtros, se muestra el que más pierde
def elegir_por_clic(clics, clave, tabla, columna):
    nuevo = next((c for c in clics if c), None)
    if nuevo:
        st.session_state[clave] = nuevo
    elegido = st.session_state.get(clave)
    if elegido not in set(tabla[columna]):
        elegido = tabla.sort_values("utilidad").iloc[0][columna]
    return elegido


# =============================================================================================
# DATOS
# =============================================================================================

if not RUTA_CSV.exists():
    st.error(f"No encuentro superstore.csv. Lo busqué en esta carpeta:\n\n{RUTA_CSV.parent}\n\n"
             "Copie el archivo superstore.csv ahí (con ese nombre exacto) y recargue la página.")
    st.stop()

superstore = cargar_datos()


# =============================================================================================
# BARRA LATERAL Y FILTROS
# =============================================================================================

st.sidebar.markdown(
    f"<div style='font-size:1.15rem;font-weight:700;letter-spacing:0.04em;color:{AZUL};line-height:1.2'>"
    f"SUPERSTORE GIANT</div><div style='font-size:0.85rem;color:{GRIS_TEXTO}'>Dirección Financiera</div>",
    unsafe_allow_html=True,
)
st.sidebar.divider()
st.sidebar.header("Filtros")

# filtro 1 · regiones, todas marcadas al inicio
regiones_todas = sorted(superstore["Region"].unique())
regiones = st.sidebar.multiselect(
    "Regiones:", options=regiones_todas, default=regiones_todas, placeholder="Elija una o más regiones",
)

# filtro 2 · rango de años
anio_min = int(superstore["anio"].min())
anio_max = int(superstore["anio"].max())
anios = st.sidebar.slider("Años:", anio_min, anio_max, (anio_min, anio_max))

# filtro 3 · una categoría, o "Todas"
categoria = st.sidebar.selectbox("Categoría:", ["Todas"] + sorted(superstore["Category"].unique()))

# como pide el proyecto
st.sidebar.divider()
with st.sidebar.expander("Fuentes y uso de IA"):
    st.markdown(
        "**Datos**\n\n"
        "Vivek468. (s.f.). *Superstore dataset* [Conjunto de datos]. Kaggle. "
        "https://www.kaggle.com/datasets/vivek468/superstore-dataset-final\n\n"
        "**Inteligencia artificial**\n\n"
        "Anthropic. (2026). *Claude* (versión Opus 5.5) [Modelo de lenguaje grande]. https://claude.ai\n\n"
        "**Referencia de diseño**\n\n"
        "Knaflic, C. N. (2015). *Storytelling with data: A data visualization guide for business "
        "professionals*. Wiley.\n\n"
        "**Cómo usamos la IA:** Claude escribió el código y revisó cada cifra contra los datos. El grupo "
        "eligió la pregunta propia, los tipos de gráfico, la paleta y el orden de la historia, y comprobó "
        "los títulos y textos con filtros extremos.\n\n"
        "**Nota sobre los datos:** el archivo trae una línea de venta repetida (filas 3406 y 3407, idénticas "
        "salvo el número de fila). La app deja una sola, así que trabaja con 9,993 líneas."
    )

filtrado = superstore[
    (superstore["Region"].isin(regiones))
    & (superstore["anio"] >= anios[0])
    & (superstore["anio"] <= anios[1])
]

if categoria != "Todas":
    filtrado = filtrado[filtrado["Category"] == categoria]


# =============================================================================================
# ENCABEZADO
# =============================================================================================

# antetítulo: más visible que un st.caption, sin competir con el título
st.markdown(
    f"<div style='font-size:0.9rem;font-weight:600;letter-spacing:0.08em;color:{AZUL}'>SUPERSTORE GIANT "
    f"<span style='font-weight:400;color:{GRIS_TEXTO}'>· DIRECCIÓN FINANCIERA</span></div>",
    unsafe_allow_html=True,
)
st.title("¿Dónde nos cuestan los descuentos?")
st.markdown(
    "Este tablero muestra en qué productos y en qué estados los descuentos le quitan rentabilidad a la empresa, "
    "y cuánto se podría recuperar con un tope de descuento. Use los filtros de la izquierda para explorar."
)

if filtrado.empty:
    st.warning("No hay ventas para esta selección. Marque al menos una región.")
    st.stop()

periodo = f"en {anios[0]}" if anios[0] == anios[1] else f"entre {anios[0]} y {anios[1]}"
st.caption(
    f"Con estos filtros: {len(filtrado):,} líneas de venta {periodo}, "
    f"de {len(regiones)} de {len(regiones_todas)} regiones."
)


# =============================================================================================
# MÉTRICAS PRINCIPALES
# =============================================================================================

ventas = filtrado["Sales"].sum()
utilidad = filtrado["Profit"].sum()
margen = utilidad / ventas * 100

# ventas con 30% o más de descuento
altos = filtrado[filtrado["descuento_alto"]]
utilidad_altos = altos["Profit"].sum()
ventas_altos = altos["Sales"].sum()

margen_empresa = superstore["Profit"].sum() / superstore["Sales"].sum() * 100
hay_filtros = len(filtrado) < len(superstore)

# por año, para las mini gráficas
por_anio = resumir(filtrado, "anio")
por_anio["utilidad_altos"] = altos.groupby("anio")["Profit"].sum().reindex(por_anio.index, fill_value=0)


# ---- cambio contra el año anterior ----
# con un solo año elegido, el anterior se busca aunque quede fuera del filtro
anio_ult = anios[1]
anio_ant = anio_ult - 1
base_anual = superstore[superstore["Region"].isin(regiones)]
if categoria != "Todas":
    base_anual = base_anual[base_anual["Category"] == categoria]


def totales_del_anio(anio):
    datos = base_anual[base_anual["anio"] == anio]
    t = dict(ventas=datos["Sales"].sum(), utilidad=datos["Profit"].sum(),
             utilidad_altos=datos.loc[datos["descuento_alto"], "Profit"].sum(), filas=len(datos))
    t["margen"] = t["utilidad"] / t["ventas"] * 100 if t["ventas"] else 0  # type: ignore
    return t


ult, ant = totales_del_anio(anio_ult), totales_del_anio(anio_ant)
hay_anterior = ult["filas"] > 0 and ant["filas"] > 0

# aclara que la flecha compara dos años, no el total
comparacion = f"{anio_ult} vs. {anio_ant}" if hay_anterior else None


def cambio_pct(clave):
    # si el año anterior no es positivo, el % no tiene sentido: va en dólares
    if not hay_anterior:
        return None
    if ant[clave] > 0:
        return f"{(ult[clave] / ant[clave] - 1) * 100:+.1f}%"
    return cambio_dinero(clave)


def cambio_dinero(clave):
    if not hay_anterior or ult[clave] == ant[clave]:
        return None
    dif = ult[clave] - ant[clave]
    return ("+" if dif > 0 else "") + dinero_corto(dif)


cambio_margen = f"{ult['margen'] - ant['margen']:+.1f} pts" if hay_anterior else None

nota_cambio = (
    f" La flecha compara {anio_ult} con {anio_ant}, con las mismas regiones y categoría." if hay_anterior
    else f" No hay datos de {anio_ant} para comparar."
)


# ---- cuatro tarjetas ----
metrica1, metrica2, metrica3, metrica4 = st.columns(4)

with metrica1:
    tarjeta(
        "Ventas", dinero_corto(ventas), por_anio["ventas"], dinero_corto, cambio_pct("ventas"),
        f"Suma de las ventas con los filtros elegidos: {dinero(ventas)}. La línea muestra cada año." + nota_cambio,
    )

with metrica2:
    tarjeta(
        "Utilidad", dinero_corto(utilidad), por_anio["utilidad"], dinero_corto, cambio_pct("utilidad"),
        f"Suma de la utilidad (ventas menos costos): {dinero(utilidad)}. La línea muestra cada año." + nota_cambio,
    )

with metrica3:
    vs_empresa = (
        f" Con estos filtros, el margen está {margen - margen_empresa:+.1f} puntos frente a toda la empresa "
        f"({margen_empresa:.1f}%)." if hay_filtros else ""
    )
    tarjeta(
        "Margen", f"{margen:.1f}%", por_anio["margen"], pct_mini, cambio_margen,
        "Variable calculada: utilidad ÷ ventas × 100. Indica cuántos centavos gana la empresa "
        "por cada dólar vendido. Se suman utilidad y ventas primero, y después se divide."
        + vs_empresa + nota_cambio.replace("La flecha", "La flecha (en puntos)"),
    )

with metrica4:
    # en dólares: si la pérdida crece, la flecha baja
    tarjeta(
        "Utilidad desc. ≥30%", dinero_corto(utilidad_altos), por_anio["utilidad_altos"], dinero_corto,
        cambio_dinero("utilidad_altos"),
        f"Suma de la utilidad de las ventas con descuento de 30% o más: {dinero(utilidad_altos)}. Si es negativa, "
        "esas ventas le restan dinero a la empresa." + nota_cambio,
    )


# ---- idea principal ----
if altos.empty:
    st.info(
        f"**Con estos filtros no hay ventas con 30% o más de descuento**, y el margen es {margen:.1f}%. "
        "Pruebe otras regiones o categorías para ver dónde están los descuentos altos."
    )
else:
    pct_ventas_altos = ventas_altos / ventas * 100
    utilidad_resto = utilidad - utilidad_altos
    verbo = "restan" if utilidad_altos < 0 else "suman"
    st.info(texto_md(
        f"**Con estos filtros, las ventas con 30% o más de descuento son el {pct_ventas_altos:.1f}% de las ventas "
        f"y {verbo} {dinero(abs(utilidad_altos))} de utilidad**, mientras el resto de las ventas gana "
        f"{dinero(utilidad_resto)}. Las pestañas muestran dónde ocurre y cuánto se podría recuperar."
    ))


# =============================================================================================
# PESTAÑAS: una pregunta de negocio por pestaña
# =============================================================================================

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    ":material/sell: 1 · El descuento",
    ":material/chair: 2 · Los productos",
    ":material/map: 3 · Las zonas",
    ":material/tune: 4 · ¿Y si ponemos un tope?",
    ":material/flag: Conclusiones",
])


# ---------------------------------------------------------------------------------------------
# pestaña 1 · ¿desde qué descuento perdemos dinero?
# ---------------------------------------------------------------------------------------------
with tab1:
    st.subheader("¿Desde qué descuento perdemos dinero?")
    como_leer(
        "Las barras muestran el margen de cada nivel de descuento, es decir, cuántos dólares "
        "gana la empresa por cada $100 vendidos. El margen es una variable que calculamos: utilidad ÷ ventas × 100. "
        "Las barras naranjas pierden dinero. La cascada de la derecha "
        "suma lo que gana o pierde cada grupo de descuentos hasta llegar a la utilidad total."
    )

    # ---- tablas ----
    por_descuento = resumir(filtrado, "Discount").reset_index()
    por_descuento["nivel"] = (por_descuento["Discount"] * 100).round().astype(int).astype(str) + "%"
    por_descuento["utilidad_txt"] = por_descuento["utilidad"].map(dinero)
    por_descuento["ventas_txt"] = por_descuento["ventas"].map(dinero)

    # quiebre: el menor descuento desde el cual todos los niveles más altos pierden dinero
    nivel_pierde = por_descuento["margen"] < 0
    quiebre = None
    for i in range(len(por_descuento)):
        if nivel_pierde.iloc[i:].all():
            quiebre = por_descuento.iloc[i]
            break

    por_tramo = resumir(filtrado, "tramo").reindex(TRAMOS, fill_value=0)
    perdida_alta = por_tramo.loc["30% o más", "utilidad"]
    ganan_demas = por_tramo.loc[["Sin descuento", "10% a 20%"], "utilidad"].sum()

    # ---- títulos calculados: siguen siendo ciertos con cualquier filtro ----
    if quiebre is not None and quiebre["Discount"] > 0:
        titulo_barras = f"Desde {quiebre['nivel']} de descuento, el margen se vuelve negativo"
    elif quiebre is not None:
        titulo_barras = "Con estos filtros, todos los niveles de descuento pierden dinero"
    elif nivel_pierde.any():
        titulo_barras = f"Con estos filtros, {nivel_pierde.sum()} de {len(nivel_pierde)} niveles de descuento pierden dinero"
    else:
        titulo_barras = "Con estos filtros, todos los niveles de descuento dejan utilidad"

    if perdida_alta < 0 and ganan_demas > 0:  # type: ignore
        titulo_cascada = (
            f"Los descuentos de 30% o más se comen<br>{de_cada_100(perdida_alta / ganan_demas * 100)} "  # type: ignore
            f"de cada $100 que ganan las demás ventas"
        )
    elif por_tramo.loc["30% o más", "filas"] == 0:
        titulo_cascada = "Con estos filtros no hay ventas<br>con 30% o más de descuento"
    else:
        titulo_cascada = f"Las ventas con 30% o más de descuento<br>suman {dinero(perdida_alta)}"

    col_barras, col_cascada = st.columns([3, 2], gap="large")

    # ---- barras: margen por nivel de descuento ----
    with col_barras:
        fig_barras = px.bar(
            por_descuento, x="nivel", y="margen",
            text=por_descuento["margen"].map(lambda m: f"{m:.1f}%"),
            custom_data=["filas", "ventas_txt", "utilidad_txt"],
        )
        fig_barras.update_traces(
            marker_color=color_por_signo(por_descuento["margen"]),
            textposition="outside", cliponaxis=False, constraintext="none",
            textfont=dict(size=12, color=GRIS_TEXTO),
            hovertemplate="<b>%{x} de descuento</b><br>Margen: %{y:.1f}%<br>"
                          "Líneas de venta: %{customdata[0]:,}<br>Ventas: %{customdata[1]}<br>"
                          "Utilidad: %{customdata[2]}<extra></extra>",
        )
        linea_cero(fig_barras)

        # el texto va arriba a la derecha, donde no hay barras
        if quiebre is not None and quiebre["Discount"] > 0:
            fig_barras.add_annotation(
                x=quiebre["nivel"], y=0, text="Aquí empieza la pérdida", showarrow=True,
                # standoff: la flecha no toca la etiqueta del nivel
                arrowcolor=NARANJA, arrowhead=2, ax=70, ay=-45, xanchor="left", standoff=26,
                font=dict(color=NARANJA, size=13),
            )

        # los nombres de los niveles van en la línea del 0%, así no los tapan las barras negativas
        fig_barras.update_xaxes(title=None, type="category", showticklabels=False, showline=False)
        for _, fila in por_descuento.iterrows():
            fig_barras.add_annotation(
                x=fila["nivel"], y=0, text=fila["nivel"],
                showarrow=False, yshift=-12 if fila["margen"] >= 0 else 12,
                font=dict(size=12, color=GRIS_TEXTO),
            )

        # sin eje Y: cada barra tiene su etiqueta
        rango = por_descuento["margen"]
        fig_barras.update_yaxes(
            visible=False,
            range=[min(rango.min(), 0) * 1.2 - 10, max(rango.max(), 0) * 1.2 + 10],
        )
        aplicar_estilo(
            fig_barras, titulo_barras,
            "Margen por nivel de descuento (utilidad ÷ ventas). Debajo de la línea, se pierde dinero.", ancho=0.6,
        )
        mostrar(fig_barras, "barras_descuento")

        pocos = por_descuento.loc[por_descuento["filas"] < 100, "nivel"].tolist()
        if pocos:
            st.caption(
                f"Ojo: {', '.join(pocos)} tienen menos de 100 líneas de venta. "
                "Pase el mouse sobre cada barra para ver cuántas son."
            )

    # ---- cascada: utilidad por tramo hasta la utilidad total ----
    with col_cascada:
        fig_cascada = go.Figure(go.Waterfall(
            x=TRAMOS + ["Utilidad total"],
            y=por_tramo["utilidad"].tolist() + [0],
            measure=["relative", "relative", "relative", "total"],
            text=[dinero(v) for v in por_tramo["utilidad"]] + [dinero(por_tramo["utilidad"].sum())],
            textposition="outside", cliponaxis=False, constraintext="none",
            textfont=dict(size=12, color=GRIS_TEXTO),
            increasing=dict(marker=dict(color=GRIS)),
            decreasing=dict(marker=dict(color=NARANJA)),
            totals=dict(marker=dict(color=GRIS_TEXTO)),
            connector=dict(line=dict(color=GRIS, width=1)),
            hovertemplate="<b>%{x}</b><br>%{text}<extra></extra>",
        ))
        fig_cascada.update_yaxes(visible=False)

        fig_cascada.update_xaxes(
            tickangle=0, tickvals=TRAMOS + ["Utilidad total"],
            ticktext=["Sin<br>descuento", "10% a<br>20%", "30%<br>o más", "<b>Utilidad<br>total</b>"],
        )

        aplicar_estilo(fig_cascada, titulo_cascada, "Utilidad por grupo de descuento, en dólares", ancho=0.4)
        mostrar(fig_cascada, "cascada_tramos")

    # ---- texto de la pestaña ----
    frases = []
    for nombre in TRAMOS:
        fila = por_tramo.loc[nombre]
        if fila["ventas"] > 0:  # type: ignore
            frases.append(
                f"**{nombre.lower()}**: margen de {fila['margen']:.1f}% en {int(fila['filas']):,} líneas de venta"  # type: ignore
            )
    hay_quiebre = quiebre is not None and quiebre["Discount"] > 0
    st.info(texto_md(
        f"Con estos filtros ({periodo}), " + "; ".join(frases) + ". "
        + (f"El quiebre está en **{quiebre['nivel']}**: desde ahí, cada nivel de descuento pierde dinero."  # type: ignore
           if hay_quiebre else "")
        # aviso si el quiebre no cae en 30%, el corte que usan las demás pestañas
        + (" Ojo: con estos filtros el quiebre no está en 30%, pero la cascada y las demás pestañas mantienen "
           "el grupo de 30% o más para comparar siempre lo mismo."
           if hay_quiebre and round(quiebre["Discount"], 2) != 0.3 else "")  # type: ignore
    ))


# ---------------------------------------------------------------------------------------------
# pestaña 2 · ¿qué productos venden mucho y aun así pierden dinero?
# ---------------------------------------------------------------------------------------------
with tab2:
    st.subheader("¿Qué productos venden mucho y aun así pierden dinero?")
    como_leer(
        "En el gráfico de burbujas, cada burbuja es una subcategoría de producto. Más a la derecha "
        "significa más descuento; más abajo, menos margen; y una burbuja más grande, más ventas. Las naranjas pierden "
        "dinero. A la derecha, el ranking se puede ordenar por margen o por utilidad total. **Haga clic** en una burbuja "
        "o en el ranking para ver el detalle de esa subcategoría abajo."
    )

    # ---- tabla: una fila por subcategoría ----
    por_sub = resumir(
        filtrado.assign(descuento_x_ventas=filtrado["Discount"] * filtrado["Sales"]), "Sub-Category",
        categoria=("Category", "first"), descuento_x_ventas=("descuento_x_ventas", "sum"),
    ).reset_index()
    # descuento ponderado por ventas
    por_sub["descuento"] = por_sub["descuento_x_ventas"] / por_sub["ventas"] * 100
    por_sub["ventas_txt"] = por_sub["ventas"].map(dinero)
    por_sub["utilidad_txt"] = por_sub["utilidad"].map(dinero)

    descuento_promedio = (filtrado["Discount"] * filtrado["Sales"]).sum() / ventas * 100

    perdedoras = por_sub[por_sub["utilidad"] < 0].sort_values("utilidad")

    if perdedoras.empty:
        titulo_burbujas = "Con estos filtros, ninguna subcategoría pierde dinero"
    elif len(perdedoras) <= 3:
        titulo_burbujas = (
            f"{unir(perdedoras['Sub-Category'])} venden {dinero(perdedoras['ventas'].sum())} "
            f"y aun así pierden dinero"
        )
    else:
        titulo_burbujas = (
            f"{len(perdedoras)} subcategorías venden {dinero(perdedoras['ventas'].sum())} y aun así pierden dinero"
        )

    col_burbujas, col_ranking = st.columns([3, 2], gap="large")

    # ---- burbujas: descuento (X), margen (Y) y ventas (tamaño) ----
    with col_burbujas:
        fig_burbujas = px.scatter(
            por_sub, x="descuento", y="margen", size="ventas", size_max=48,
            custom_data=["Sub-Category", "categoria", "ventas_txt", "utilidad_txt"],
        )
        fig_burbujas.update_traces(
            marker=dict(
                color=color_por_signo(por_sub["utilidad"]),
                opacity=0.85, line=dict(color="white", width=1),
            ),
            # al hacer clic, la burbuja elegida resalta
            selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=0.45)),
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>Descuento promedio: %{x:.1f}%<br>"
                          "Margen: %{y:.1f}%<br>Ventas: %{customdata[2]}<br>Utilidad: %{customdata[3]}"
                          "<extra></extra>",
        )

        linea_cero(fig_burbujas)
        fig_burbujas.add_vline(x=descuento_promedio, line_color=GRIS_TEXTO, line_width=1, line_dash="dot")
        fig_burbujas.add_annotation(
            x=descuento_promedio, y=1, yref="paper", text=f"Descuento promedio: {descuento_promedio:.1f}%",
            showarrow=False, xanchor="left", xshift=6, font=dict(size=12, color=GRIS_TEXTO),
        )

        # ---- etiquetas directas, para leer el gráfico sin pasar el mouse ----
        # rango fijo: así se sabe en qué pixel queda cada burbuja
        rango_x = [por_sub["descuento"].min() - 3, por_sub["descuento"].max() + 3]
        # más aire arriba, para los nombres
        rango_y = [por_sub["margen"].min() - 8, por_sub["margen"].max() + 12]
        # área aproximada del gráfico en pixeles
        ancho_px, alto_px = 560, 290

        def a_pixel(x, y):
            return ((x - rango_x[0]) / (rango_x[1] - rango_x[0]) * ancho_px,
                    (y - rango_y[0]) / (rango_y[1] - rango_y[0]) * alto_px)

        # radio en pixeles (size_max=48, así que el máximo es 24)
        por_sub["radio"] = 24 * (por_sub["ventas"] / por_sub["ventas"].max()) ** 0.5
        burbujas_px = [(*a_pixel(f["descuento"], f["margen"]), f["radio"]) for _, f in por_sub.iterrows()]
        ocupado = []  # cajas de las etiquetas ya puestas

        def choca(caja, propia):
            izq, abajo, der, arriba = caja
            if izq < 0 or der > ancho_px or abajo < 0 or arriba > alto_px:
                return True
            for i, (bx, by, r) in enumerate(burbujas_px):
                if i == propia:
                    continue
                cx, cy = min(max(bx, izq), der), min(max(by, abajo), arriba)
                # 4 px de holgura
                if (bx - cx) ** 2 + (by - cy) ** 2 < (r + 4) ** 2:
                    return True
            return any(not (der < o[0] or izq > o[2] or arriba < o[1] or abajo > o[3]) for o in ocupado)

        def etiquetar(fila, indice, color, negrita=False, posiciones=("arriba", "derecha", "abajo", "izquierda")):
            texto = f"<b>{fila['Sub-Category']}</b>" if negrita else fila["Sub-Category"]
            ancho_txt, alto_txt = 7 * len(fila["Sub-Category"]) + 4, 15
            bx, by, r = burbujas_px[indice]

            # caja en pixeles y ajuste del texto para cada posición
            opciones = {
                "arriba": ((bx - ancho_txt / 2, by + r + 2, bx + ancho_txt / 2, by + r + 2 + alto_txt),
                           dict(xanchor="center", yanchor="bottom", yshift=r + 2)),
                "abajo": ((bx - ancho_txt / 2, by - r - 2 - alto_txt, bx + ancho_txt / 2, by - r - 2),
                          dict(xanchor="center", yanchor="top", yshift=-(r + 2))),
                "derecha": ((bx + r + 3, by - alto_txt / 2, bx + r + 3 + ancho_txt, by + alto_txt / 2),
                            dict(xanchor="left", xshift=r + 3)),
                "izquierda": ((bx - r - 3 - ancho_txt, by - alto_txt / 2, bx - r - 3, by + alto_txt / 2),
                              dict(xanchor="right", xshift=-(r + 3))),
            }
            for nombre in posiciones:
                caja, ajuste = opciones[nombre]
                if not choca(caja, indice):
                    ocupado.append(caja)
                    fig_burbujas.add_annotation(
                        x=fila["descuento"], y=fila["margen"], text=texto, showarrow=False,
                        font=dict(size=12 if negrita else 11, color=color), **ajuste,
                    )
                    return

            # si no cabe pegado, el nombre va más lejos, unido por una línea fina
            for distancia in (r + 22, r + 40, r + 60):
                for dx, dy in ((0, 1), (1, 1), (-1, 1), (1, 0), (-1, 0), (1, -1), (-1, -1), (0, -1)):
                    largo = (dx * dx + dy * dy) ** 0.5
                    cx, cy = bx + dx / largo * distancia, by + dy / largo * distancia
                    caja = (cx - ancho_txt / 2, cy - alto_txt / 2, cx + ancho_txt / 2, cy + alto_txt / 2)
                    if not choca(caja, indice):
                        ocupado.append(caja)
                        fig_burbujas.add_annotation(
                            x=fila["descuento"], y=fila["margen"], text=texto,
                            # ay positivo es hacia abajo
                            showarrow=True, arrowhead=0, arrowwidth=0.8, arrowcolor=GRIS, standoff=r,
                            ax=cx - bx, ay=-(cy - by), font=dict(size=12 if negrita else 11, color=color),
                        )
                        return

        # primero las que pierden, en naranja y negrita
        for indice, fila in por_sub.loc[perdedoras.index].iterrows():
            etiquetar(fila, por_sub.index.get_loc(indice), NARANJA, negrita=True,
                      posiciones=("abajo", "derecha", "izquierda", "arriba"))

        # después, en gris: las medianas o grandes y la de mayor margen (la que nombra el ranking)
        ganan = por_sub[por_sub["utilidad"] >= 0]
        nombrar = ganan[ganan["radio"] >= 24 * 0.2 ** 0.5].sort_values("ventas", ascending=False)
        if not ganan.empty:
            nombrar = pd.concat([nombrar, ganan.loc[[ganan["margen"].idxmax()]]]).drop_duplicates("Sub-Category")
        for indice, fila in nombrar.iterrows():
            etiquetar(fila, por_sub.index.get_loc(indice), GRIS_TEXTO)

        fig_burbujas.update_xaxes(title="Descuento promedio (%)", ticksuffix="%", showline=False, range=rango_x)
        fig_burbujas.update_yaxes(title="Margen (%)", ticksuffix="%", range=rango_y)
        aplicar_estilo(
            fig_burbujas, titulo_burbujas,
            "Cada burbuja es una subcategoría; el tamaño son las ventas. Debajo de la línea de 0%, se pierde dinero.",
            alto=520, ancho=0.6,
        )
        evento_burbujas = mostrar(fig_burbujas, "burbujas_subcategorias", clicable=True)

    # ---- ranking (lollipop) ----
    with col_ranking:
        # solo cambia este gráfico
        medida = st.radio(
            "Ordenar el ranking por:", ["Margen", "Utilidad total"], horizontal=True, key="medida_tab2",
            help="La utilidad total premia a lo que vende mucho; el margen muestra cuánto se gana por cada dólar.",
        )
        columna = "margen" if medida == "Margen" else "utilidad"
        ranking = por_sub.sort_values(columna, ascending=False).reset_index(drop=True)
        etiquetas = [f"{v:.1f}%" if columna == "margen" else dinero(v) for v in ranking[columna]]
        colores = color_por_signo(ranking["utilidad"])

        fig_lollipop = go.Figure()
        for i, fila in ranking.iterrows():
            fig_lollipop.add_trace(go.Scatter(
                x=[0, fila[columna]], y=[fila["Sub-Category"]] * 2, mode="lines",
                line=dict(color=colores[i], width=2), hoverinfo="skip",  # type: ignore
            ))
        fig_lollipop.add_trace(go.Scatter(
            x=ranking[columna], y=ranking["Sub-Category"], mode="markers+text",
            marker=dict(color=colores, size=11), text=etiquetas,
            # la etiqueta va afuera del punto
            textposition=["middle left" if v < 0 else "middle right" for v in ranking[columna]],
            textfont=dict(size=12, color=GRIS_TEXTO), cliponaxis=False,
            # al hacer clic, los demás puntos y sus cifras se siguen leyendo (sin esto, Plotly los deja casi invisibles)
            selected=dict(marker=dict(opacity=1)),
            unselected=dict(marker=dict(opacity=1), textfont=dict(color=GRIS_TEXTO)),
            customdata=ranking[["margen", "utilidad_txt"]],
            hovertemplate="<b>%{y}</b><br>Margen: %{customdata[0]:.1f}%<br>Utilidad: %{customdata[1]}<extra></extra>",
        ))
        linea_cero(fig_lollipop, vertical=True)

        fig_lollipop.update_yaxes(autorange="reversed", title=None)

        valores = ranking[columna]
        amplitud = max(valores.max(), 0) - min(valores.min(), 0)
        aire_izq = 0.6 if valores.min() < 0 else 0.05
        fig_lollipop.update_xaxes(
            visible=False,
            range=[min(valores.min(), 0) - aire_izq * amplitud, max(valores.max(), 0) + 0.18 * amplitud],
        )

        mejor, peor = ranking.iloc[0], ranking.iloc[-1]
        if columna == "margen":
            titulo_ranking = (
                f"Por cada $100 vendidos, {mejor['Sub-Category']} gana {de_cada_100(mejor['margen'])}<br>"
                f"y {peor['Sub-Category']} {pierde_o_gana(peor['margen'])} {de_cada_100(peor['margen'])}"
            )
        else:
            titulo_ranking = (
                f"{mejor['Sub-Category']} deja la mayor utilidad: {dinero(mejor['utilidad'])};<br>"
                f"{peor['Sub-Category']} {pierde_o_gana(peor['utilidad'])} {dinero(abs(peor['utilidad']))}"
            )

        aplicar_estilo(fig_lollipop, titulo_ranking, f"Subcategorías ordenadas por {medida.lower()}", alto=520, ancho=0.4)
        fig_lollipop.update_layout(margin=dict(r=70))
        evento_lollipop = mostrar(fig_lollipop, "lollipop_subcategorias", clicable=True)

    # ---- detalle de la subcategoría elegida ----
    sub_elegida = elegir_por_clic(
        [
            clic_nuevo(evento_burbujas, "clic_burbuja",
                       lambda pt: (pt.get("customdata") or [por_sub.iloc[pt["point_index"]]["Sub-Category"]])[0]),
            clic_nuevo(evento_lollipop, "clic_lollipop", lambda pt: pt.get("y")),
        ],
        "sub_elegida", por_sub, "Sub-Category",
    )
    datos_sub = filtrado[filtrado["Sub-Category"] == sub_elegida]
    fila_sub = por_sub.set_index("Sub-Category").loc[sub_elegida]

    with st.container(border=True):
        encabezado_detalle(sub_elegida, "haga clic en otra burbuja o en el ranking para cambiarla")
        col_det_graf, col_det_txt = st.columns([3, 2], gap="large")

        with col_det_graf:
            det = resumir(datos_sub, "tramo").reindex(TRAMOS, fill_value=0).reset_index()
            det = det[det["filas"] > 0]

            fig_det = go.Figure(go.Bar(
                x=det["margen"], y=det["tramo"], orientation="h",
                marker_color=color_por_signo(det["margen"]),
                text=[f"{m:.1f}%" for m in det["margen"]], textposition="outside", cliponaxis=False,
                textfont=dict(size=12, color=GRIS_TEXTO), customdata=det[["filas"]],
                hovertemplate="<b>%{y}</b><br>Margen: %{x:.1f}%<br>Líneas de venta: %{customdata[0]:,}<extra></extra>",
            ))
            linea_cero(fig_det, vertical=True)
            ext = max(det["margen"].abs().max(), 1)
            fig_det.update_xaxes(visible=False, range=[-ext * 1.9 if det["margen"].min() < 0 else 0, ext * 1.4])
            fig_det.update_yaxes(title=None, autorange="reversed")

            peor_tramo = det.sort_values("margen").iloc[0]
            titulo_det = (
                f"{sub_elegida} pierde {de_cada_100(peor_tramo['margen'])} de cada $100 con {peor_tramo['tramo'].lower()}"
                if peor_tramo["margen"] < 0 else f"{sub_elegida} gana dinero en todos los tramos de descuento"
            )
            aplicar_estilo(fig_det, titulo_det, "Margen de la subcategoría por tramo de descuento", alto=280, ancho=0.6)
            mostrar(fig_det, "detalle_subcategoria")

        with col_det_txt:
            por_estado_sub = datos_sub.groupby("State")["Profit"].sum().sort_values()
            pierde_en = por_estado_sub[por_estado_sub < 0].head(3)
            pct_alto_sub = datos_sub.loc[datos_sub["descuento_alto"], "Sales"].sum() / fila_sub["ventas"] * 100

            st.metric("Utilidad con estos filtros", dinero_corto(fila_sub["utilidad"]), border=True)
            st.markdown(texto_md(
                f"Vende {dinero(fila_sub['ventas'])} con un margen de {fila_sub['margen']:.1f}%. "
                f"El {pct_alto_sub:.0f}% de sus ventas lleva 30% o más de descuento. "
                + (f"Donde más pierde: {unir([f'{e} ({dinero(v)})' for e, v in pierde_en.items()])}."
                   if not pierde_en.empty else "No pierde dinero en ningún estado.")
            ))

    # ---- cuidado: el descuento no lo explica todo ----
    pierden_sin_descuento = por_sub[(por_sub["utilidad"] < 0) & (por_sub["descuento"] < descuento_promedio)]
    ganan_con_descuento = por_sub[(por_sub["utilidad"] > 0) & (por_sub["descuento"] > descuento_promedio)]
    avisos = []

    if not pierden_sin_descuento.empty:
        avisos.append(
            f"{unir(pierden_sin_descuento['Sub-Category'])} "
            f"{plural(len(pierden_sin_descuento), 'pierde', 'pierden')} dinero con menos descuento que el "
            f"promedio de {descuento_promedio:.1f}%: ahí la causa parece ser otra, como el precio o el costo"
        )

    if not ganan_con_descuento.empty:
        mejor_con_desc = ganan_con_descuento.sort_values("margen", ascending=False).iloc[0]
        avisos.append(
            f"{mejor_con_desc['Sub-Category']} descuenta en promedio {mejor_con_desc['descuento']:.1f}%, más que el "
            f"{descuento_promedio:.1f}% general, y aun así gana {mejor_con_desc['margen']:.1f}%"
        )

    st.markdown(texto_md(
        "**Cuidado:** el descuento ayuda a explicar las pérdidas, pero no es la única causa. "
        + ("; ".join(avisos) + "." if avisos else "Revise también precios y costos antes de decidir.")
    ))

    # ---- texto de la pestaña: las categorías (pregunta guía 4) ----
    por_cat = resumir(filtrado, "Category")
    frases_cat = [
        f"**{cat}** vende {dinero(fila['ventas'])} y {'deja' if fila['utilidad'] >= 0 else 'pierde'} "
        f"{dinero(abs(fila['utilidad']))} ({fila['margen']:.1f}% de margen)"
        for cat, fila in por_cat.sort_values("ventas", ascending=False).iterrows()
    ]
    peor_cat = por_cat["margen"].idxmin()
    st.info(texto_md(
        "Con estos filtros, " + "; ".join(frases_cat) + ". "
        + (f"Para comparar categorías conviene el margen, porque no depende de cuánto vende cada una: "
           f"**{peor_cat}** gana solo {por_cat.loc[peor_cat, 'margen']:.1f} centavos por cada dólar vendido."  # type: ignore
           if len(por_cat) > 1 else "")
    ))


# ---------------------------------------------------------------------------------------------
# pestaña 3 · ¿dónde se concentran las pérdidas?
# ---------------------------------------------------------------------------------------------
with tab3:
    st.subheader("¿Dónde se concentran las pérdidas?")
    como_leer(
        "En el mapa, cada estado se pinta según su margen: naranja si pierde dinero y gris si gana; "
        "mientras más intenso, más lejos de 0%. A la derecha, las barras muestran qué parte de las ventas de cada estado "
        "se hizo sin descuento, con 10% a 20% o con 30% o más. **Haga clic** en un estado del mapa o de las barras "
        "para ver su detalle. Al final, el mapa de calor cruza categoría y región."
    )

    # ---- tabla: una fila por estado ----
    por_estado = resumir(
        filtrado.assign(ventas_altas=filtrado["Sales"].where(filtrado["descuento_alto"], 0)), "State",
        region=("Region", "first"), ventas_altas=("ventas_altas", "sum"),
    ).reset_index()
    por_estado["pct_alto"] = por_estado["ventas_altas"] / por_estado["ventas"] * 100
    por_estado["codigo"] = por_estado["State"].map(CODIGOS_ESTADO)
    por_estado["utilidad_txt"] = por_estado["utilidad"].map(dinero)

    estados_pierden = por_estado[por_estado["utilidad"] < 0].sort_values("utilidad")
    usan_alto = estados_pierden[estados_pierden["pct_alto"] > 0]
    # estados que nunca dan 30% o más de descuento
    sin_alto = por_estado[por_estado["pct_alto"] == 0]

    total_estados = len(por_estado)
    if estados_pierden.empty:
        titulo_mapa = f"Con estos filtros, ninguno de los {total_estados} estados pierde dinero"
    elif len(usan_alto) == len(estados_pierden):
        titulo_mapa = (
            f"{len(estados_pierden)} de {total_estados} estados pierden dinero, "
            f"y {plural(len(estados_pierden), 'vende', 'todos venden')} con descuentos de 30% o más"
        )
    else:
        titulo_mapa = (
            f"{len(estados_pierden)} de {total_estados} estados pierden dinero; "
            f"{len(usan_alto)} de ellos venden con descuentos de 30% o más"
        )

    # ---- mezcla de descuentos: los estados que pierden y los 5 que más ganan ----
    ganadores = por_estado[por_estado["utilidad"] > 0].sort_values("utilidad", ascending=False).head(5)
    comparar = pd.concat([estados_pierden, ganadores])
    mezcla = (
        filtrado[filtrado["State"].isin(comparar["State"])]
        .groupby(["State", "tramo"], observed=False)["Sales"].sum()
        .reset_index()
    )
    # cada barra suma 100%
    mezcla["pct"] = mezcla["Sales"] / mezcla.groupby("State")["Sales"].transform("sum") * 100
    etiqueta = dict(zip(comparar["State"], comparar["State"] + " · " + comparar["utilidad_txt"]))
    mezcla["estado"] = mezcla["State"].map(etiqueta)
    orden_estados = [etiqueta[s] for s in comparar["State"]]

    # estados que pierden y nunca venden sin descuento
    nunca_sin = [
        s for s in estados_pierden["State"]
        if mezcla.loc[(mezcla["State"] == s) & (mezcla["tramo"] == "Sin descuento"), "Sales"].sum() == 0
    ]
    if nunca_sin and len(nunca_sin) == len(estados_pierden) and len(nunca_sin) > 1:
        titulo_mezcla = f"Ninguno de los {len(nunca_sin)} estados que pierden vende sin descuento"
    elif nunca_sin and len(nunca_sin) <= 4:
        titulo_mezcla = f"{unir(nunca_sin)} {plural(len(nunca_sin), 'nunca vende', 'nunca venden')} sin descuento"
    elif nunca_sin:
        titulo_mezcla = f"{len(nunca_sin)} de los {len(estados_pierden)} estados que pierden nunca venden sin descuento"
    elif not estados_pierden.empty:
        titulo_mezcla = "Los estados que pierden venden más con descuentos altos"
    else:
        titulo_mezcla = "Mezcla de descuentos de los estados que más ganan"

    # ---- fila 1: mapa y mezcla de descuentos, con la misma altura ----
    n_comparar = len(estados_pierden) + min(5, int((por_estado["utilidad"] > 0).sum()))
    # 40 px por cada estado de las barras
    alto_fila = max(480, 150 + 40 * n_comparar)

    # se rellenan los títulos para que los dos empiecen a la misma altura
    sub_mapa = (
        "Margen por estado. Naranja: pierde dinero; gris: gana; más intenso, más lejos de 0%. "
        "Solo aparecen los estados con ventas."
    )
    sub_mezcla = (
        f"Ventas por tramo de descuento. Arriba, los {len(estados_pierden)} estados que pierden; "
        f"abajo, los {len(ganadores)} que más ganan."
    )
    # ancho=0.6 aunque la columna es la mitad: evita una palabra sola en otra línea
    partes_mapa = partir_encabezado(titulo_mapa, sub_mapa, ancho=0.6)
    partes_mezcla = partir_encabezado(titulo_mezcla, sub_mezcla, ancho=0.6)
    lineas_fila = dict(
        min_lineas_titulo=max(len(partes_mapa[0]), len(partes_mezcla[0])),
        min_lineas_sub=max(len(partes_mapa[1]), len(partes_mezcla[1])),
    )

    col_mapa, col_mezcla = st.columns(2, gap="large")

    # ---- mapa: margen por estado ----
    fig_mapa = px.choropleth(
        por_estado, locations="codigo", locationmode="USA-states", scope="usa",
        color="margen", color_continuous_scale=ESCALA_MARGEN, range_color=(-30, 30),
        custom_data=["State", "utilidad_txt", "pct_alto", "filas"],
    )
    fig_mapa.update_traces(
        marker_line_color=GRIS, marker_line_width=0.6,
        # al hacer clic, los demás estados no se destiñen: el color es el dato, y el estado elegido
        # ya se nombra en el recuadro de detalle (sin esto, Plotly los deja casi blancos)
        selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
        hovertemplate="<b>%{customdata[0]}</b><br>Margen: %{z:.1f}%<br>Utilidad: %{customdata[1]}<br>"
                      "Ventas con 30% o más de descuento: %{customdata[2]:.1f}%<br>"
                      "Líneas de venta: %{customdata[3]:,}<extra></extra>",
    )

    # solo los estados con ventas, sin mapa de fondo; fitbounds acerca el mapa a ellos
    fig_mapa.update_geos(
        showland=False, showsubunits=False, showcoastlines=False, showcountries=False, showlakes=False,
        bgcolor="white", showframe=False, fitbounds="locations",
    )
    fig_mapa.update_layout(dragmode=False)
    aplicar_estilo(fig_mapa, titulo_mapa, sub_mapa, alto=alto_fila, ancho=0.6, **lineas_fila)

    # barra de colores debajo del mapa, para no tapar estados
    fig_mapa.update_layout(
        coloraxis_colorbar=dict(
            title=dict(text="Margen", side="top", font=dict(size=12)), orientation="h",
            len=0.6, thickness=10, x=0.5, xanchor="center", y=-0.02, yanchor="top",
            tickvals=[-30, 0, 30], ticktext=["-30% o menos", "0%", "30% o más"], tickfont=dict(size=12),
            outlinewidth=0,
        ),
        margin=dict(b=90),
    )
    evento_mapa = mostrar(fig_mapa, "mapa_estados", clicable=True, donde=col_mapa)                  #type: ignore

    # aviso si algún estado tiene muy pocas ventas
    estado_chico = por_estado.nsmallest(1, "filas").iloc[0]
    nota_mapa = "El mapa necesita conexión a internet para dibujarse."
    if estado_chico["filas"] < 10:
        lineas = plural(estado_chico["filas"], "línea", "líneas")
        nota_mapa = (
            f"Algunos estados tienen muy pocas ventas ({estado_chico['State']} tiene {estado_chico['filas']} "
            f"{lineas} de venta); su margen puede ser extremo. Pase el mouse para ver cuántas son. " + nota_mapa
        )
    col_mapa.caption(nota_mapa)

    # ---- barras apiladas: ventas de cada estado por tramo de descuento ----
    with col_mezcla:
        fig_mezcla = px.bar(
            mezcla, x="pct", y="estado", color="tramo", orientation="h",
            category_orders={"estado": orden_estados, "tramo": TRAMOS},
            color_discrete_map=COLOR_TRAMO,
            # el porcentaje, solo si el tramo es lo bastante ancho
            text=mezcla["pct"].map(lambda p: f"{p:.0f}%" if p >= 10 else ""),
            custom_data=["tramo"],
        )
        fig_mezcla.update_traces(
            textposition="inside", insidetextanchor="middle", constraintext="none",
            textfont=dict(size=12, color="white"),
            hovertemplate="<b>%{y}</b><br>%{customdata[0]}: %{x:.1f}% de las ventas<extra></extra>",
        )

        # texto blanco solo sobre el naranja; sobre los dos grises, oscuro (se lee mejor en un proyector)
        # unselected: al hacer clic, las barras no se apagan y cada texto conserva su color
        for tramo in TRAMOS:
            color_texto = "white" if tramo == "30% o más" else TINTA
            fig_mezcla.update_traces(
                selector=dict(name=tramo), textfont_color=color_texto,
                unselected=dict(marker=dict(opacity=1), textfont=dict(color=color_texto)),
            )

        fig_mezcla.update_xaxes(visible=False, range=[0, 100])
        fig_mezcla.update_yaxes(title=None)
        aplicar_estilo(fig_mezcla, titulo_mezcla, sub_mezcla, alto=alto_fila, ancho=0.6, **lineas_fila)

        # leyenda arriba de las barras
        fig_mezcla.update_layout(
            # una sola barra por estado (si no, Plotly pone los tramos uno al lado del otro)
            barmode="stack", bargap=0.3, showlegend=True,
            legend=dict(title=None, orientation="h", x=0, xanchor="left", y=1.0, yanchor="bottom",
                        traceorder="normal"),
            margin=dict(t=fig_mezcla.layout.margin.t + 30),  # type: ignore
        )
        fig_mezcla.update_traces(offsetgroup=None, alignmentgroup=None)
        evento_mezcla = mostrar(fig_mezcla, "mezcla_estados", clicable=True)

    # ---- detalle del estado elegido ----
    codigo_a_estado = dict(zip(por_estado["codigo"], por_estado["State"]))
    estado_elegido = elegir_por_clic(
        [
            clic_nuevo(evento_mapa, "clic_mapa", lambda pt: codigo_a_estado.get(
                pt.get("location"), por_estado.iloc[pt["point_index"]]["State"] if "point_index" in pt else None)),
            clic_nuevo(evento_mezcla, "clic_mezcla", lambda pt: str(pt.get("y", "")).split(" · ")[0] or None),
        ],
        "estado_elegido", por_estado, "State",
    )
    datos_estado = filtrado[filtrado["State"] == estado_elegido]
    fila_estado = por_estado.set_index("State").loc[estado_elegido]

    with st.container(border=True):
        encabezado_detalle(estado_elegido, "haga clic en otro estado del mapa o de las barras para cambiarlo")
        col_est_graf, col_est_txt = st.columns([3, 2], gap="large")

        with col_est_graf:
            sub_est = resumir(datos_estado, "Sub-Category").sort_values("utilidad")
            sub_est["utilidad_txt"] = sub_est["utilidad"].map(dinero)

            fig_est = go.Figure(go.Bar(
                x=sub_est["utilidad"], y=sub_est.index, orientation="h",
                marker_color=color_por_signo(sub_est["utilidad"]),
                text=sub_est["utilidad_txt"], textposition="outside", cliponaxis=False,
                textfont=dict(size=11, color=GRIS_TEXTO),
                hovertemplate="<b>%{y}</b><br>Utilidad: %{text}<extra></extra>",
            ))
            linea_cero(fig_est, vertical=True)
            ext = max(sub_est["utilidad"].abs().max(), 1)
            fig_est.update_xaxes(visible=False, range=[
                -ext * 1.45 if sub_est["utilidad"].min() < 0 else 0, ext * 1.45 if sub_est["utilidad"].max() > 0 else 0,
            ])
            # la tabla va de la mayor pérdida a la mayor ganancia: invertido, la mayor pérdida queda arriba,
            # que es lo que nombra el título
            fig_est.update_yaxes(title=None, autorange="reversed")

            pierden_est = sub_est[sub_est["utilidad"] < 0]
            titulo_est = (
                f"En {estado_elegido}, {unir(pierden_est.index[:2])} "
                f"{plural(min(len(pierden_est), 2), 'concentra', 'concentran')} la mayor pérdida"
                if not pierden_est.empty else f"En {estado_elegido}, ninguna subcategoría pierde dinero"
            )
            aplicar_estilo(fig_est, titulo_est, "Utilidad por subcategoría en el estado, en dólares",
                           alto=max(300, 120 + 22 * len(sub_est)), ancho=0.6)
            mostrar(fig_est, "detalle_estado")

        with col_est_txt:
            st.metric("Utilidad del estado", dinero_corto(fila_estado["utilidad"]), border=True)
            st.metric("Margen del estado", f"{fila_estado['margen']:.1f}%", border=True)
            desc_min = datos_estado["Discount"].min() * 100
            st.markdown(texto_md(
                f"{estado_elegido} ({fila_estado['region']}) tiene {int(fila_estado['filas']):,} líneas de venta. "
                f"El {fila_estado['pct_alto']:.0f}% de sus ventas lleva 30% o más de descuento, y su descuento más "
                f"bajo es {desc_min:.0f}%."
            ))

    # ---- fila 2: mapa de calor y texto de la pestaña ----
    col_calor, col_texto = st.columns([2, 3], gap="large")

    with col_calor:
        # margen por categoría (filas) y región (columnas)
        cruce = resumir(filtrado, ["Category", "Region"])
        tabla_calor = cruce["margen"].unstack()

        negativas = cruce[cruce["margen"] < 0]
        peor_cat_reg = cruce["margen"].idxmin()
        peor_combinacion = f"{peor_cat_reg[0]} en {peor_cat_reg[1]}"  # type: ignore
        peor_margen = f"{cruce.loc[peor_cat_reg, 'margen']:.1f}%"  # type: ignore
        if len(negativas) == 1:
            titulo_calor = f"{peor_combinacion} es la única<br>combinación que pierde: {peor_margen}"
        elif len(negativas) > 1:
            titulo_calor = f"{len(negativas)} combinaciones pierden; la peor es<br>{peor_combinacion}: {peor_margen}"
        else:
            titulo_calor = f"La combinación con menor margen es<br>{peor_combinacion}: {peor_margen}"

        # misma escala que el mapa
        fig_calor = px.imshow(
            tabla_calor, color_continuous_scale=ESCALA_MARGEN, zmin=-30, zmax=30, aspect="auto",
        )
        fig_calor.update_traces(
            xgap=3, ygap=3, hovertemplate="<b>%{y} en %{x}</b><br>Margen: %{z:.1f}%<extra></extra>",
        )

        # texto blanco solo sobre el naranja intenso (pérdida de 20% o más); sobre los grises y el naranja claro,
        # texto oscuro, que se lee mejor en un proyector
        for categoria_fila, fila in tabla_calor.iterrows():
            for region_col, valor in fila.items():
                if pd.notna(valor):
                    fig_calor.add_annotation(
                        x=region_col, y=categoria_fila, text=f"{valor:.1f}%", showarrow=False,
                        font=dict(size=13, color="white" if valor <= -20 else TINTA),
                    )

        # sin barra de colores: cada celda tiene su número
        fig_calor.update_layout(coloraxis_showscale=False)
        fig_calor.update_xaxes(title=None, side="top", linecolor="white")
        fig_calor.update_yaxes(title=None)
        aplicar_estilo(fig_calor, titulo_calor, "Margen por categoría y región", alto=380, ancho=0.4)

        # espacio para los nombres de las regiones, arriba
        fig_calor.update_layout(margin=dict(t=fig_calor.layout.margin.t + 30))  # type: ignore
        mostrar(fig_calor, "calor_categoria_region")

    # ---- texto de la pestaña ----
    frases_zona = []

    if not estados_pierden.empty:
        perdida_estados = estados_pierden["utilidad"].sum()
        top3 = estados_pierden.head(3)
        frase = (
            f"**{len(estados_pierden)} {plural(len(estados_pierden), 'estado pierde', 'estados pierden')} "
            f"{dinero(abs(perdida_estados))}**"
        )
        # la concentración solo tiene sentido si hay más de tres estados con pérdida
        if len(estados_pierden) > 3:
            frase += (
                f", y {unir(top3['State'])} suman el "
                f"{top3['utilidad'].sum() / perdida_estados * 100:.0f}% de esa pérdida"
            )
        else:
            frase += f" ({unir(estados_pierden['State'])})"
        frases_zona.append(frase)

    if not sin_alto.empty:
        margen_sin_alto = sin_alto["utilidad"].sum() / sin_alto["ventas"].sum() * 100
        pierden_sin_alto = (sin_alto["utilidad"] < 0).sum()
        frases_zona.append(
            f"los **{len(sin_alto)} estados que nunca venden con 30% o más de descuento** ganan "
            f"{margen_sin_alto:.1f}% y "
            + ("**ninguno pierde dinero**" if pierden_sin_alto == 0 else f"{pierden_sin_alto} pierden dinero")
        )

    # la conclusión solo se escribe si los datos filtrados la respaldan
    concluye = (
        not estados_pierden.empty
        and len(usan_alto) == len(estados_pierden)
        and (sin_alto.empty or (sin_alto["utilidad"] >= 0).all())
    )
    if frases_zona:
        col_texto.info(texto_md(
            "Con estos filtros, " + "; ".join(frases_zona) + ". "
            + ("La pérdida no es de una región entera: está en los estados que usan descuentos altos."
               if concluye else "")
        ))
    else:
        col_texto.info("Con estos filtros no hay estados con pérdida ni estados sin descuentos de 30% o más.")


# ---------------------------------------------------------------------------------------------
# pestaña 4 · pregunta propia: si los descuentos altos no venden más, ¿cuánto ganaríamos con un tope?
# ---------------------------------------------------------------------------------------------
with tab4:
    st.subheader("¿Cuánto ganaríamos con un tope de descuento?")

    st.markdown(
        "El caso sugiere que el descuento sube las ventas a costa de la rentabilidad. Si los descuentos altos "
        "no venden más unidades (lo comparamos en el gráfico de abajo), solo regalan margen. **Mueva el tope** "
        "para ver cuánta utilidad se recuperaría si ningún descuento pudiera superarlo."
    )

    # abierta: el proyecto pide contar cómo surgió la pregunta y para qué le sirve a la gerencia
    with st.expander("Por qué hicimos esta pregunta", icon=":material/lightbulb:", expanded=True):
        st.markdown(
            "**Cómo surgió:** el caso dice que la empresa sospecha que el descuento *sube las ventas a costa de la "
            "rentabilidad*. Quisimos comprobar la primera parte: ¿de verdad se venden más unidades cuando hay "
            "descuento? Si no es así, el descuento alto solo regala margen."
        )
        st.markdown(
            "**Para qué le sirve a la gerencia:** las pestañas anteriores dicen *dónde* se pierde; esta dice *qué "
            "hacer y cuánto vale*. Mueva el tope y vea cuánta utilidad tendría la empresa si ningún descuento "
            "pudiera superarlo."
        )

    # ---- tope y simulación ----
    # columna angosta: un slider ancho es difícil de mover con precisión
    col_tope, _ = st.columns([2, 3], gap="large")
    with col_tope:
        tope_pct = st.slider(
            "Tope máximo de descuento:", min_value=0, max_value=80, value=20, step=5, format="%d%%",
            key="tope_tab4",
            help="Ningún descuento podría superar este valor; los descuentos menores al tope no cambian. "
                 "Se usan los mismos filtros de la barra lateral. Con 80% nada cambia, porque ningún "
                 "descuento lo supera.",
        )

    tope = tope_pct / 100
    ventas_tope, utilidad_tope = simular_tope(filtrado, tope)
    utilidad_con_tope = utilidad_tope.sum()
    margen_con_tope = utilidad_con_tope / ventas_tope.sum() * 100
    diferencia = utilidad_con_tope - utilidad

    # ---- tres métricas ----
    sim1, sim2, sim3 = st.columns(3)

    with sim1:
        # stretch: misma altura aunque solo dos tengan flecha
        st.metric("Utilidad hoy", dinero_corto(utilidad), border=True, height="stretch")

    with sim2:
        st.metric(
            f"Utilidad con tope de {tope_pct}%", dinero_corto(utilidad_con_tope), border=True, height="stretch",
            delta=f"{'+' if diferencia >= 0 else '-'}{dinero_corto(abs(diferencia))} "
                  f"({diferencia / abs(utilidad) * 100:+.0f}%)" if utilidad != 0 and round(diferencia) != 0 else None,
        )

    with sim3:
        st.metric(
            "Margen con tope", f"{margen_con_tope:.1f}%", border=True, height="stretch",
            delta=f"{margen_con_tope - margen:+.1f} pts" if round(diferencia) != 0 else None,
        )

    col_evidencia, col_simulador = st.columns([2, 3], gap="large")

    # título de la curva (se usa abajo); va aquí para alinear la altura de los dos gráficos
    descuento_maximo = filtrado["Discount"].max() * 100
    if tope_pct >= descuento_maximo:
        titulo_curva = f"Con un tope de {tope_pct}%, nada cambia: ningún descuento lo supera"
    else:
        titulo_curva = (
            f"Con un tope de {tope_pct}%, la utilidad sería {dinero(utilidad_con_tope)}: "
            f"{diferencia / abs(utilidad) * 100:+.0f}% frente a hoy"
        )

    # ---- barras: unidades promedio de cada producto en un pedido, por tramo de descuento ----
    # es la evidencia de la pregunta: si con más descuento se compraran más unidades, la barra naranja sería más alta
    with col_evidencia:
        # sumar primero y dividir después: unidades vendidas ÷ líneas de venta (cada línea es un producto en un pedido)
        unidades = (
            filtrado.groupby("tramo", observed=True)
            .agg(unidades=("Quantity", "sum"), lineas=("Quantity", "size"))
            .reindex([t for t in TRAMOS if t in set(filtrado["tramo"])])
            .reset_index()
        )
        unidades["promedio"] = unidades["unidades"] / unidades["lineas"]
        unidades["nombre"] = unidades["tramo"].str.replace("Sin descuento", "Sin<br>descuento")
        promedio = unidades.set_index("tramo")["promedio"]

        # compara sin descuento con 30% o más, si los dos tramos existen con estos filtros;
        # el resultado ("igual", "mas" o "menos") lo usan el título y el texto "Cuidado" de abajo
        comparacion_unidades = None
        if {"Sin descuento", "30% o más"} <= set(promedio.index):
            sin_desc, alto = promedio["Sin descuento"], promedio["30% o más"]
            # menos de 10% de diferencia se lee como "lo mismo"
            if abs(alto - sin_desc) / sin_desc < 0.10:
                comparacion_unidades = "igual"
            else:
                comparacion_unidades = "mas" if alto > sin_desc else "menos"

        if comparacion_unidades == "igual":
            titulo_unidades = (
                f"Más descuento no vende más: {alto:.1f} unidades con 30% o más y {sin_desc:.1f} sin descuento"
            )
        elif comparacion_unidades is not None:
            titulo_unidades = (
                f"Con 30% o más de descuento se compran {alto:.1f} unidades, frente a {sin_desc:.1f} "
                f"sin descuento"
            )
        else:
            titulo_unidades = "Unidades promedio de cada producto en un pedido, según el descuento"

        fig_unidades = px.bar(
            unidades, x="nombre", y="promedio", color="tramo", color_discrete_map=COLOR_TRAMO,
            text=unidades["promedio"].map(lambda v: f"{v:.1f}"), custom_data=["lineas"],
        )
        fig_unidades.update_traces(
            textposition="outside", textfont=dict(size=15, color=TINTA), cliponaxis=False, width=0.6,
            hovertemplate="<b>%{x}</b><br>%{y:.2f} unidades en promedio<br>%{customdata[0]:,} líneas de venta<extra></extra>",
        )
        # el eje empieza en 0: así se ve que las barras tienen casi la misma altura
        fig_unidades.update_xaxes(title=None, tickfont=dict(size=12))
        fig_unidades.update_yaxes(visible=False, range=[0, unidades["promedio"].max() * 1.25])
        fig_unidades.update_layout(showlegend=False)
        aplicar_estilo(
            fig_unidades, titulo_unidades, "Unidades promedio de cada producto en un pedido, según su descuento",
            alto=440, ancho=0.4, min_lineas_titulo=len(partir_encabezado(titulo_curva, "", 0.6)[0]), min_lineas_sub=2,
        )
        mostrar(fig_unidades, "barras_unidades")

    # ---- curva: utilidad para cada tope, de 0% a 80% ----
    with col_simulador:
        curva = pd.DataFrame({"tope": range(0, 85, 5)})
        curva["utilidad"] = [simular_tope(filtrado, t / 100)[1].sum() for t in curva["tope"]]
        curva["utilidad_txt"] = curva["utilidad"].map(dinero)

        fig_curva = px.line(curva, x="tope", y="utilidad", custom_data=["utilidad_txt"])
        fig_curva.update_traces(
            line=dict(color=GRIS_OSCURO, width=3),
            hovertemplate="Tope de %{x}%<br>Utilidad: %{customdata[0]}<extra></extra>",
        )

        # la utilidad de hoy, como referencia
        fig_curva.add_hline(y=utilidad, line_color=GRIS_TEXTO, line_width=1, line_dash="dot")
        fig_curva.add_annotation(
            x=2, y=utilidad, text=f"Hoy: {dinero(utilidad)}", showarrow=False,
            xanchor="left", yanchor="top", yshift=-4, font=dict(size=12, color=GRIS_TEXTO),
        )

        # el tope elegido; cerca del borde derecho, la cifra va a la izquierda
        fig_curva.add_trace(go.Scatter(
            x=[tope_pct], y=[utilidad_con_tope], mode="markers+text", marker=dict(color=AZUL, size=14),
            text=[f"<b>{dinero(utilidad_con_tope)}</b>"],
            textposition="top left" if tope_pct >= 60 else "top right",
            textfont=dict(size=13, color=AZUL), hoverinfo="skip", cliponaxis=False,
        ))

        # ejes fijos, para que el gráfico no salte al mover el tope
        valores = pd.concat([curva["utilidad"], pd.Series([utilidad])])
        rango = max(valores.max() - valores.min(), 1)
        fig_curva.update_xaxes(title="Tope máximo de descuento", ticksuffix="%", dtick=10, range=[-2, 82])
        fig_curva.update_yaxes(
            title=None, tickprefix="$", tickformat=",.0f", color=GRIS_TEXTO,
            range=[valores.min() - rango * 0.15, valores.max() + rango * 0.12],
        )
        aplicar_estilo(
            fig_curva, titulo_curva, "Utilidad simulada según el tope, vendiendo las mismas unidades", alto=440, ancho=0.6,
            min_lineas_titulo=len(partir_encabezado(titulo_unidades, "", 0.4)[0]), min_lineas_sub=2,
        )
        mostrar(fig_curva, "curva_tope")

    # ---- supuestos y método ----
    # lo que dicen los datos sobre las unidades cambia con los filtros: la frase sigue al gráfico de barras
    if comparacion_unidades == "igual":
        frase_unidades = "Con estos filtros, los datos muestran que el descuento no aumenta las unidades de cada producto"
    elif comparacion_unidades == "menos":
        frase_unidades = (
            f"Con estos filtros, el descuento de 30% o más vende incluso menos unidades de cada producto "
            f"({alto:.1f} frente a {sin_desc:.1f})"
        )
    elif comparacion_unidades == "mas":
        # utilidad promedio de cada línea con 30% o más: sumar primero, dividir después
        por_linea_alto = por_tramo.loc["30% o más", "utilidad"] / por_tramo.loc["30% o más", "filas"]
        frase_unidades = (
            f"Con estos filtros, el descuento de 30% o más sí vende más unidades de cada producto "
            f"({alto:.1f} frente a {sin_desc:.1f}), "
            + (f"pero cada una de esas líneas pierde {dinero(abs(por_linea_alto))} en promedio: vender más con ese "
               f"descuento es perder más" if por_linea_alto < 0
               else f"y cada una de esas líneas gana {dinero(por_linea_alto)} en promedio: aquí el tope podría "
                    f"costar ventas que sí dejan utilidad")
        )
    else:
        frase_unidades = "Con estos filtros no hay ventas sin descuento y con 30% o más para comparar las unidades"

    st.markdown(texto_md(
        "**Cuidado:** es un escenario, no una promesa. Supone que los clientes comprarían las mismas unidades con "
        f"menos descuento. {frase_unidades}. Además, los datos no muestran las ventas que no se hicieron: algunos "
        "clientes podrían comprar menos o irse. Conviene probar el tope en pocos estados antes de aplicarlo a todos."
    ))

    utilidad_10_20 = por_tramo.loc["10% a 20%", "utilidad"]
    st.markdown(texto_md(
        "**¿Por qué proponemos 20% y no 0%?** Como el escenario supone las mismas unidades, la curva siempre "
        "sube cuando baja el tope: por sí sola no sirve para elegirlo. Elegimos 20% porque en toda la empresa es el "
        "último nivel con margen positivo (pestaña 1), y porque las ventas con 10% a 20% de descuento todavía "
        + (f"dejan utilidad: {dinero(utilidad_10_20)} con estos filtros. " if utilidad_10_20 > 0  # type: ignore
           else f"suelen dejar utilidad (con estos filtros suman {dinero(utilidad_10_20)}). ")
        + "Quitar esos descuentos arriesga perder clientes en ventas que hoy sí ganan."
    ))

    with st.expander("¿Cómo se calcula la simulación?"):
        st.markdown(texto_md(
            "Para cada línea de venta:\n"
            "1. **Precio de lista** = venta ÷ (1 − descuento). Es lo que se habría cobrado sin descuento.\n"
            "2. **Costo** = venta − utilidad. El costo no cambia con el descuento.\n"
            "3. **Descuento nuevo** = el menor entre el descuento real y el tope.\n"
            "4. **Utilidad nueva** = precio de lista × (1 − descuento nuevo) − costo.\n\n"
            "Ejemplo: una venta de $60 con 40% de descuento tiene precio de lista $100. Si su utilidad era −$15, "
            "su costo es $75. Con un tope de 20%, se cobraría $80 y la utilidad sería $5."
        ))

    # ---- texto de la pestaña ----
    afectadas = filtrado["Discount"] > tope
    if afectadas.any() and diferencia > 0:
        recupero_estado = (utilidad_tope - filtrado["Profit"]).groupby(filtrado["State"]).sum().sort_values(ascending=False)
        top_estados = recupero_estado.head(3)
        st.info(texto_md(
            f"Con estos filtros, un tope de {tope_pct}% cambiaría {afectadas.sum():,} líneas de venta "
            f"({afectadas.mean() * 100:.1f}% del total) y subiría la utilidad de {dinero(utilidad)} a "
            f"**{dinero(utilidad_con_tope)}**. El {top_estados.sum() / diferencia * 100:.0f}% de esa mejora "
            f"vendría de {unir(top_estados.index)}."
        ))
    else:
        st.info(f"Con estos filtros, ningún descuento supera {tope_pct}%: el tope no cambia nada.")


# ---------------------------------------------------------------------------------------------
# pestaña 5 · conclusiones y recomendaciones
# ---------------------------------------------------------------------------------------------
with tab5:
    st.subheader("Conclusiones y recomendaciones para la Dirección Financiera")

    # escenario recomendado: tope de 20%
    _, utilidad_tope_20 = simular_tope(filtrado, 0.20)
    utilidad_20 = utilidad_tope_20.sum()

    # ---- conclusión: lo que se gana y de dónde sale la pérdida ----
    if utilidad_20 > utilidad and utilidad > 0:
        frase_tope = (
            f"**Con un tope de 20% al descuento, la utilidad podría pasar de {dinero_corto(utilidad)} a "
            f"{dinero_corto(utilidad_20)} ({(utilidad_20 - utilidad) / utilidad * 100:+.0f}%).**"
        )
    elif utilidad_20 > utilidad:
        # si hoy hay pérdida, se da el cambio en vez del %
        frase_tope = (
            f"**Con un tope de 20% al descuento, la empresa pasaría de perder {dinero_corto(abs(utilidad))} a "
            f"{'ganar' if utilidad_20 >= 0 else 'perder'} {dinero_corto(abs(utilidad_20))}.**"
        )
    else:
        frase_tope = (
            f"**Con estos filtros, un tope de 20% no cambiaría la utilidad ({dinero_corto(utilidad)}, "
            f"margen de {margen:.1f}%).**"
        )

    frase_perdida = ""
    if utilidad_altos < 0:
        frase_perdida = f" Hoy las ventas con 30% o más de descuento restan {dinero_corto(abs(utilidad_altos))}" + (
            ", y la pérdida se concentra en "
            + ("un estado." if len(estados_pierden) == 1 else f"{len(estados_pierden)} estados.")
            if not estados_pierden.empty else "."
        )
    st.markdown(texto_md(frase_tope + frase_perdida))

    # ---- tres tarjetas: la cifra, la acción en negrita y una sola razón en gris ----
    rec1, rec2, rec3 = st.columns(3, gap="medium")

    # recomendación 1: el tope (pestañas 1 y 4)
    with rec1:
        with st.container(border=True, height="stretch"):
            st.markdown("##### :material/percent: 1 · Tope de 20%")
            if utilidad_20 > utilidad:
                st.metric("Utilidad adicional estimada", "+" + dinero_corto(utilidad_20 - utilidad))
                st.markdown("**Ningún descuento por encima de 20%.**")
                # la razón, solo si los datos la respaldan
                if quiebre is not None and quiebre["Discount"] > 0:                                 #type: ignore
                    st.caption(f"Desde {quiebre['nivel']} de descuento, el margen es negativo.")    #type: ignore
                # misma regla que el título de la pestaña 4: menos de 10% de diferencia entre tramos
                elif len(promedio) > 1 and (promedio.max() - promedio.min()) / promedio.min() < 0.10:
                    st.caption("El descuento no vende más unidades de cada producto.")
            else:
                st.metric("Utilidad adicional estimada", "$0")
                st.caption("Con estos filtros ningún descuento supera 20%: el tope no cambiaría nada.")

    # recomendación 2: los estados (pestaña 3)
    with rec2:
        with st.container(border=True, height="stretch"):
            st.markdown("##### :material/map: 2 · Estados")
            if not estados_pierden.empty:
                st.metric("Pérdida de esos estados", dinero_corto(estados_pierden["utilidad"].sum()))
                st.markdown(f"**Corregir primero {unir(estados_pierden.head(3)['State'])}.**")
                if nunca_sin and len(nunca_sin) == len(estados_pierden):
                    st.caption(
                        "Ese estado nunca vende sin descuento." if len(estados_pierden) == 1
                        else f"Ninguno de los {len(estados_pierden)} estados que pierden vende sin descuento."
                    )
                elif not sin_alto.empty and (sin_alto["utilidad"] >= 0).all():
                    st.caption(f"Los {len(sin_alto)} estados que nunca dan 30% o más de descuento ganan dinero.")
            else:
                st.metric("Pérdida de esos estados", "$0")
                st.caption("Con estos filtros ningún estado pierde dinero: mantener la política actual.")

    # recomendación 3: los productos (pestaña 2)
    with rec3:
        with st.container(border=True, height="stretch"):
            st.markdown("##### :material/inventory_2: 3 · Productos")
            if not perdedoras.empty:
                st.metric("Pérdida de esos productos", dinero_corto(perdedoras["utilidad"].sum()))
                con_desc = perdedoras[perdedoras["descuento"] > descuento_promedio]
                sin_desc = perdedoras[perdedoras["descuento"] <= descuento_promedio]
                if not con_desc.empty:
                    st.markdown(f"**No descontar {unir(con_desc['Sub-Category'])} por encima de 20%.**")
                    if not sin_desc.empty:
                        st.caption(
                            f"Además, revisar precio y costo de {unir(sin_desc['Sub-Category'])}: "
                            f"{plural(len(sin_desc), 'pierde', 'pierden')} aun con poco descuento."
                        )
                else:
                    st.markdown(f"**Revisar precio y costo de {unir(sin_desc['Sub-Category'])}.**")
                    st.caption(f"{plural(len(sin_desc), 'Pierde', 'Pierden')} aun con poco descuento.")
            else:
                peor_sub = por_sub.sort_values("margen").iloc[0]
                st.metric("Pérdida de esos productos", "$0")
                st.caption(texto_md(
                    f"Ninguna subcategoría pierde dinero con estos filtros. La de menor margen es "
                    f"{peor_sub['Sub-Category']}, con {peor_sub['margen']:.1f}%."
                ))

    # ---- siguiente paso y límites ----
    n_pierden = len(estados_pierden)
    if n_pierden >= 3:
        donde_probar = f"en dos o tres de los {n_pierden} estados que pierden"
    elif n_pierden == 2:
        donde_probar = f"en los dos estados que pierden ({unir(estados_pierden['State'])})"
    elif n_pierden == 1:
        donde_probar = f"en {estados_pierden['State'].iloc[0]}, el único estado que pierde"
    else:
        donde_probar = "en dos o tres estados que usen descuentos altos"

    st.markdown(
        f":material/flag: **Siguiente paso:** probar el tope de 20% durante un trimestre {donde_probar}, "
        "medir unidades, clientes y utilidad frente a estados sin cambio y, si funciona, extenderlo a todos."
    )
    with st.expander("Límites del análisis", icon=":material/info:"):
        st.markdown(
            "- Los datos van de 2014 a 2017 y traen ventas, descuento y utilidad por línea, pero no cómo se "
            "calcula el costo de cada producto.\n"
            "- El escenario del tope supone que los clientes comprarían las mismas unidades.\n"
            "- Mostramos relación entre descuento y pérdida, no una prueba de causa."
        )
