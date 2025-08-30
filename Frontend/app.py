# app.py

import streamlit as st
import requests
import pandas as pd

# --- 1. CONFIGURACIÓN INICIAL ---

# URL base de tu API desplegada en Azure
# ¡IMPORTANTE! Asegúrate de que esta URL sea la correcta para tu App Service.
API_BASE_URL = "https://api-modelo-e2g9etg8efhphtdn.canadacentral-01.azurewebsites.net"

# --- 2. DISEÑO DE LA INTERFAZ DE USUARIO (UI) ---

st.set_page_config(page_title="Recomendador de Viviendas", layout="wide")
st.title("🏡 Sistema de Recomendación de Viviendas")
st.write("Esta aplicación utiliza modelos de Machine Learning para estimar el precio de una vivienda, asignarle un clúster y encontrar propiedades similares.")

# Usaremos la barra lateral para el formulario de entrada
st.sidebar.header("Ingrese las Características de la Vivienda")

# --- Formulario de Entrada ---

# Opciones para los campos categóricos (¡ajústalas a tus datos reales!)
opciones_tipo = ['Vivienda Sencilla', 'Vivienda Lujo', 'Interés Medio', 'Social']
opciones_zona = ['Urbana', 'Rural']
opciones_obra = ['Completa', 'Gris']

# Widgets de Streamlit para cada campo
superficie = st.sidebar.number_input("Superficie Construida (mt²)", min_value=10.0, max_value=1000.0, value=90.0, step=10.0)
habitaciones = st.sidebar.number_input("Número de Habitaciones", min_value=1, max_value=20, value=3, step=1)
pisos = st.sidebar.number_input("Número de Pisos", min_value=1, max_value=10, value=2, step=1)
hab_mt2 = st.sidebar.number_input("Ratio Habitaciones/mt²", min_value=0.01, max_value=1.0, value=0.06, step=0.01)
tipo = st.sidebar.selectbox("Tipo de Vivienda", options=opciones_tipo)
zona = st.sidebar.selectbox("Zona", options=opciones_zona)
obra = st.sidebar.selectbox("Estado de la Obra", options=opciones_obra)

# Botón para iniciar el proceso
buscar_btn = st.sidebar.button("Predecir y Buscar Similares")


# --- 3. LÓGICA DE LA APLICACIÓN ---

# Esta parte del código solo se ejecuta cuando el usuario hace clic en el botón
if buscar_btn:
    # a. Crear el payload (JSON) para las APIs de predicción
    payload_prediccion = {
        "Superficie_Construida": superficie,
        "Numero_Habitaciones": habitaciones,
        "Numero_Pisos": pisos,
        "Habitaciones_mt2": hab_mt2,
        "Tipo": tipo,
        "Zona": zona,
        "Obra": obra
    }

    # Usar un spinner para mostrar que algo está sucediendo
    with st.spinner('Realizando predicciones y buscando en la base de datos... Por favor, espere.'):
        try:
            # b. Llamar a la API de Regresión
            url_regresor = f"{API_BASE_URL}/predict/regresor"
            response_regresor = requests.post(url_regresor, json=payload_prediccion)
            response_regresor.raise_for_status() # Lanza un error si la petición falla (ej. 404, 500)
            resultado_regresor = response_regresor.json()
            precio_predicho = resultado_regresor.get("prediction")

            # c. Llamar a la API de Cluster
            url_cluster = f"{API_BASE_URL}/predict/cluster"
            response_cluster = requests.post(url_cluster, json=payload_prediccion)
            response_cluster.raise_for_status()
            resultado_cluster = response_cluster.json()
            cluster_asignado = resultado_cluster.get("cluster")

            # d. Verificar que obtuvimos los resultados necesarios
            if precio_predicho is None or cluster_asignado is None:
                st.error("No se pudo obtener la predicción o el clúster. Verifique la respuesta de la API.")
            else:
                st.success("¡Predicciones obtenidas con éxito!")
                
                # Mostrar los resultados de las primeras dos APIs
                col1, col2 = st.columns(2)
                col1.metric("Precio Estimado", f"${precio_predicho:,.2f}")
                col2.metric("Clúster Asignado", f"Clúster #{cluster_asignado}")
                
                # e. Crear el payload para la API de Búsqueda
                payload_busqueda = {
                    "cluster": cluster_asignado,
                    "precio": precio_predicho,
                    "tipo": tipo # Usamos el tipo de la vivienda original
                }

                # f. Llamar a la API de Búsqueda
                url_busqueda = f"{API_BASE_URL}/search/viviendas"
                response_busqueda = requests.post(url_busqueda, json=payload_busqueda)
                response_busqueda.raise_for_status()
                viviendas_similares = response_busqueda.json()
                
                # g. Mostrar los resultados de la búsqueda
                st.subheader("Viviendas Similares Encontradas")
                if not viviendas_similares:
                    st.info("No se encontraron viviendas similares con los criterios de búsqueda.")
                else:
                    # Convertir la lista de JSONs a un DataFrame de Pandas para una mejor visualización
                    df_resultados = pd.DataFrame(viviendas_similares)
                    
                    # Opcional: limpiar y reordenar las columnas para que se vea mejor
                    columnas_a_mostrar = [
                        'Tipo', 'Zona', 'Obra', 'Superficie_Construida', 'Numero_Habitaciones', 
                        'Precio', 'cluster'
                    ]
                    # Filtramos solo las columnas que existen en el DataFrame
                    columnas_existentes = [col for col in columnas_a_mostrar if col in df_resultados.columns]
                    st.dataframe(df_resultados[columnas_existentes])

        except requests.exceptions.RequestException as e:
            st.error(f"Error al conectar con la API: {e}")
        except Exception as e:
            st.error(f"Ocurrió un error inesperado: {e}")