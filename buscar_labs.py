import time
import unicodedata
import pandas as pd

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# -------- CONFIG --------

ARCHIVO_ENTRADA  = "ALTAS_FARMATIC_COMPARADO.xlsx"
ARCHIVO_SALIDA   = "ALTAS_FARMATIC_CON_CODIGOS.xlsx"
ESPERA_SEGUNDOS  = 20   # timeout Selenium
PAUSA_ENTRE_FILAS = 1   # segundos entre búsquedas


def quitar_tildes(texto):
    """Normaliza texto quitando tildes y pasando a minúsculas."""
    return ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    ).lower()


# -------- LEER EXCEL --------

df = pd.read_excel(ARCHIVO_ENTRADA)

# Crear columna CODIGO_DFG (columna J) si no existe
if "CODIGO_DFG" not in df.columns:
    if len(df.columns) < 10:
        df.insert(9, "CODIGO_DFG", "")
    else:
        df["CODIGO_DFG"] = ""

total = len(df)
print(f"Total de filas en el Excel: {total}")


# -------- ABRIR NAVEGADOR --------

driver = webdriver.Chrome()
wait = WebDriverWait(driver, ESPERA_SEGUNDOS)

driver.get("https://www.dfgip.es/modulolibra/index.php?crtl=usuario&opc=login")

print("\nHaz login en DFG y pulsa ENTER aquí para continuar...")
input()

driver.get("https://www.dfgip.es/modulolibra/index.php?crtl=pedidos&opc=inicia")

print("\nIniciando búsqueda de códigos...\n")
encontrados = 0
no_encontrados = 0
omitidos = 0


# -------- LOOP PRODUCTOS --------

for i, row in df.iterrows():

    descripcion = str(row.iloc[8]).strip()   # columna I

    # Saltar filas vacías
    if descripcion in ("", "nan"):
        omitidos += 1
        continue

    # Saltar filas ya procesadas (reanudación automática)
    codigo_existente = str(df.iloc[i, 9]).strip()
    if codigo_existente not in ("", "nan"):
        print(f"[{i+1}/{total}] Ya procesado ({descripcion}): {codigo_existente}")
        omitidos += 1
        continue

    print(f"[{i+1}/{total}] Buscando: {descripcion}")

    try:
        # Esperar y limpiar el buscador
        buscador = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, 'input[ng-model="query"]')
            )
        )
        buscador.clear()
        buscador.send_keys(descripcion)
        buscador.send_keys(Keys.ENTER)

        # Esperar a que aparezca al menos una fila con id "tr-articulo-XXXXXXX"
        # Este es el selector más fiable según la estructura real de la web
        primera_fila = wait.until(
            EC.visibility_of_element_located(
                (By.XPATH, "//tr[starts-with(@id,'tr-articulo-')]")
            )
        )

        # Extraer el código del atributo id: "tr-articulo-0009877" → "0009877"
        tr_id = primera_fila.get_attribute("id")
        codigo = tr_id.replace("tr-articulo-", "").strip()

        # Verificación extra: intentar leer el span ng-binding de la primera celda
        # por si el id no contiene el valor correcto
        if not codigo:
            codigo = primera_fila.find_element(
                By.XPATH, ".//td//span[@class='ng-binding']"
            ).text.strip()

        print(f"  → Código encontrado: {codigo}")
        df.iloc[i, 9] = codigo
        encontrados += 1

    except Exception as e:
        print(f"  → No encontrado ({type(e).__name__})")
        df.iloc[i, 9] = "X"
        no_encontrados += 1

    # Guardar progreso tras cada fila (evita perder datos si el script falla)
    # Si el archivo está abierto en Excel, guarda en un archivo temporal
    try:
        df.to_excel(ARCHIVO_SALIDA, index=False)
    except PermissionError:
        df.to_excel(ARCHIVO_SALIDA.replace(".xlsx", "_temp.xlsx"), index=False)
        print("  ⚠ Excel en uso, progreso guardado en archivo _temp.xlsx")

    time.sleep(PAUSA_ENTRE_FILAS)


# -------- RESUMEN FINAL --------

driver.quit()
try:
    df.to_excel(ARCHIVO_SALIDA, index=False)
except PermissionError:
    archivo_alternativo = ARCHIVO_SALIDA.replace(".xlsx", "_temp.xlsx")
    df.to_excel(archivo_alternativo, index=False)
    print(f"\n AVISO: No se pudo guardar '{ARCHIVO_SALIDA}' (esta abierto en Excel).")
    print(f"  Resultado guardado en: {archivo_alternativo}")
    print(f"  Cierra Excel y renombra el archivo _temp.xlsx.")

print("\n=============================")
print(f"  Proceso terminado")
print(f"  Encontrados  : {encontrados}")
print(f"  No encontrados: {no_encontrados}")
print(f"  Omitidos     : {omitidos}")
print(f"  Archivo guardado: {ARCHIVO_SALIDA}")
print("=============================")