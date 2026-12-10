"""Hace instalable la app en el celular: ícono del iPhone (09/12/2026) y manifiesto para Android (10/12/2026).

Safari no usa el ícono de la pestaña: busca <link rel="apple-touch-icon">, que Streamlit no pone. Chrome de Android, sin un
manifiesto con display standalone, abre el acceso directo con la barra de título y la dirección arriba; con el manifiesto
ofrece «Instalar app» y la abre a pantalla completa. Lo corre el Dockerfile al armar la imagen, sobre el index.html del
paquete de Streamlit; los archivos salen de static/ (--server.enableStaticServing).
"""
import pathlib
import sys

import streamlit

index = pathlib.Path(streamlit.__file__).parent / "static" / "index.html"
html = index.read_text(encoding="utf-8")
etiquetas = (
    '<link rel="apple-touch-icon" sizes="180x180" href="./app/static/apple-touch-icon.png">'
    '<meta name="apple-mobile-web-app-title" content="Dra. Petratti">'
    '<meta name="apple-mobile-web-app-capable" content="yes">'
    '<link rel="manifest" href="./app/static/manifest.json">'
    '<meta name="theme-color" content="#0f7c7e">'
)
if "apple-touch-icon" in html:
    print("Ya tenía el ícono del iPhone y el manifiesto.")
    sys.exit(0)
if "</head>" not in html:
    sys.exit(f"No encontré </head> en {index}: revisar la versión de Streamlit.")
index.write_text(html.replace("</head>", etiquetas + "</head>", 1), encoding="utf-8")
print(f"Ícono del iPhone y manifiesto agregados en {index}")
