

#SOLEMNE 2_CAMILO_AMIGO
#IMPORTACIONES NECESARIAS Y VISTA A LO LARGO DE ESTE CURSO
import requests
import pandas as pd
import streamlit as st
from datetime import date


# 1. CONFIGURACIÓN DE LA APLICACIÓN


st.set_page_config(
    page_title="Calendario de Turnos Mineros",
    layout="wide"
)

MESES = [
    "Enero", "Febrero", "Marzo", "Abril",
    "Mayo", "Junio", "Julio", "Agosto",
    "Septiembre", "Octubre", "Noviembre", "Diciembre"
]

DIAS = [
    "Lunes", "Martes", "Miércoles", "Jueves",
    "Viernes", "Sábado", "Domingo"
]


# 2. CONEXIÓN Y LECTURA DE LA API


@st.cache_data(ttl=3600)
def consultar_feriados(anio):

    url = f"https://api.boostr.cl/holidays/{anio}.json"

    respuesta = requests.get(url, timeout=30)
    respuesta.raise_for_status()

    datos = respuesta.json()

    return pd.DataFrame(datos["data"])



# 3. PROCESAMIENTO DE DATOS


def procesar_feriados(df, fecha_inicio, dias_turno):

    df = df.copy()

    # Conversión de fechas
    df["Fecha"] = pd.to_datetime(df["date"])

    # Identificación del mes y día de la semana
    df["Mes"] = df["Fecha"].dt.month
    df["Día"] = df["Fecha"].dt.dayofweek.map(
        dict(enumerate(DIAS))
    )

    # Duración completa del ciclo
    ciclo = dias_turno * 2

    # Diferencia respecto al inicio del turno
    diferencia = (
        df["Fecha"] - pd.Timestamp(fecha_inicio)
    ).dt.days

    # Posición de cada feriado dentro del ciclo
    posicion = diferencia % ciclo

    # Clasificación del feriado
    df["Estado"] = posicion.apply(
        lambda x: "Trabajo" if x < dias_turno else "Descanso"
    )

    df["Irrenunciable"] = df["inalienable"].map(
        {True: "Sí", False: "No"}
    )

    df = df.rename(columns={
        "title": "Feriado",
        "type": "Tipo"
    })

    return df.sort_values("Fecha")



# 4. CÁLCULO DE INDICADORES


def calcular_indicadores(df):

    total = len(df)

    trabajo = len(df[df["Estado"] == "Trabajo"])
    descanso = len(df[df["Estado"] == "Descanso"])

    porcentaje = trabajo / total * 100 if total else 0

    return total, trabajo, descanso, porcentaje


# 5. DISTRIBUCIÓN MENSUAL


def calcular_distribucion_mensual(df):

    mensual = df.groupby("Mes").size().reindex(
        range(1, 13), fill_value=0
    )

    total = len(df)

    porcentaje = mensual / total * 100 if total else mensual

    resultado = pd.DataFrame({
        "Mes": MESES,
        "Cantidad": mensual.values,
        "Porcentaje": porcentaje.round(2).values
    })

    return resultado



# 6. INTERFAZ PRINCIPAL


def main():

    st.title("Calendario de Turnos Mineros")
    st.caption("Planificación de turnos y feriados en Chile para nosotros los Mineros")

    # 6.1 Definición del turno
 

    st.header("Elige yu turno, cuando empezaste y en que año")

    col1, col2, col3 = st.columns(3)

    with col1:

        turno = st.selectbox(
            "Sistema de turno",
            ["7x7", "14x14"]
        )

    with col2:

        fecha_inicio = st.date_input(
            "Primer día de trabajo",
            value=date.today()
        )

    with col3:

        anio = st.number_input(
            "Año de análisis",
            min_value=2000,
            max_value=2100,
            value=date.today().year,
            step=1
        )

    dias_turno = 7 if turno == "7x7" else 14

    # 6.2 Obtención y procesamiento de información


    try:

        df = consultar_feriados(int(anio))

        if df.empty:
            st.warning("No existen feriados disponibles.")
            return

        df = procesar_feriados(
            df, fecha_inicio, dias_turno
        )

    except (requests.RequestException, ValueError, KeyError) as error:

        st.error(f"No fue posible obtener los datos: {error}")
        return


    # 6.3 Indicadores generales

    st.divider()
    st.header("2. Indicadores generales")

    total, trabajo, descanso, porcentaje = calcular_indicadores(df)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total de feriados", total)
    c2.metric("Feriados trabajados", trabajo)
    c3.metric("Feriados en descanso", descanso)
    c4.metric("Porcentaje trabajado", f"{porcentaje:.2f}%")

   
    # 6.4 Gráfico mensual
 

    st.divider()
    st.header("3. Distribución mensual de feriados")

    mensual = calcular_distribucion_mensual(df)

    st.bar_chart(
        mensual,
        x="Mes",
        y="Porcentaje",
        x_label="Mes",
        y_label="Porcentaje de feriados (%)",
        sort=False
    )

    st.caption(
        "Porcentaje mensual respecto del total anual de feriados."
    )

    
    # 6.5 Detalle de feriados
   

    st.divider()
    st.header("4. Detalle de feriados")

    filtro = st.selectbox(
        "Mostrar feriados",
        ["Trabajo", "Descanso", "Todos"]
    )

    detalle = df.copy()

    if filtro != "Todos":
        detalle = detalle[detalle["Estado"] == filtro]

    detalle["Fecha"] = detalle["Fecha"].dt.strftime("%d-%m-%Y")

    columnas = [
        "Fecha", "Día", "Feriado",
        "Tipo", "Irrenunciable", "Estado"
    ]

    st.dataframe(
        detalle[columnas],
        hide_index=True,
        use_container_width=True
    )

    st.write(f"Cantidad de feriados: {len(detalle)}")

    st.divider()
    st.caption("Fuente de información: FeriadosApp - Boostr")


# 7. EJECUCIÓN PRINCIPAL VERIFICA LA EJECUCION Y AYUDA A TENER MAS ORDEN.

if __name__ == "__main__":

    from streamlit.runtime import exists

    if exists():
        main()
    else:
        import sys
        from streamlit.web import cli

        sys.argv = ["streamlit", "run", __file__]
        sys.exit(cli.main())