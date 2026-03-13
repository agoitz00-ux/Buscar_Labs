import time
from bs4 import BeautifulSoup
from docx import Document

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


BASE_URL = "https://tienda.farmaciaplazaguipuzcoa.com"


# iniciar navegador
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
driver.get(BASE_URL)

time.sleep(5)

doc = Document()
doc.add_heading("CATALOGO FARMACIA PLAZA GUIPUZCOA", 0)


###############################################
# EXTRAER MENU
###############################################

def get_menu():

    categorias = {}

    menu = driver.find_elements(By.CSS_SELECTOR,"li.top-level-menu-li")

    actions = ActionChains(driver)

    for m in menu:

        try:

            actions.move_to_element(m).perform()
            time.sleep(2)

            links = m.find_elements(By.TAG_NAME,"a")

            main = links[0].text.strip()

            if main not in ["PARAFARMACIA","MEDICAMENTOS OTC"]:
                continue

            categorias[main] = []

            for l in links[1:]:

                name = l.text.strip()
                url = l.get_attribute("href")

                if name and url:
                    categorias[main].append((name,url))

        except:
            pass

    return categorias


###############################################
# EXTRAER PRODUCTO
###############################################

def scrape_product(category, url):

    driver.get(url)
    time.sleep(2)

    soup = BeautifulSoup(driver.page_source, "html.parser")

    name = soup.select_one('h1[itemprop="name"]')
    name = name.text.strip() if name else ""

    sku = soup.select_one('#product_reference span')
    sku = sku.text.strip() if sku else ""

    condition = soup.select_one('#product_condition span')
    condition = condition.text.strip() if condition else ""

    price = soup.select_one('#our_price_display')
    price = price.text.strip() if price else ""

    currency = soup.select_one('meta[itemprop="priceCurrency"]')
    currency = currency["content"] if currency else ""

    image = soup.select_one('#bigpic')
    image = image["src"] if image else ""

    url_meta = soup.select_one('meta[itemprop="url"]')
    url_meta = url_meta["content"] if url_meta else url

    availability = soup.select_one('[itemprop="availability"]')
    availability = availability["href"].split("/")[-1] if availability else ""

    print("Producto:", name)

    doc.add_heading(name, level=3)

    doc.add_paragraph(f"Categoria: {category}")
    doc.add_paragraph(f"URL: {url_meta}")
    doc.add_paragraph(f"Referencia: {sku}")
    doc.add_paragraph(f"Condición: {condition}")
    doc.add_paragraph(f"Precio: {price} {currency}")
    doc.add_paragraph(f"Disponibilidad: {availability}")
    doc.add_paragraph(f"Imagen: {image}")

    # ficha tecnica
    table = soup.select("table.table-data-sheet tr")

    if table:

        doc.add_heading("Ficha técnica", level=4)

        for row in table:

            cols = row.find_all("td")

            if len(cols) == 2:

                key = cols[0].text.strip()
                value = cols[1].text.strip()

                doc.add_paragraph(f"{key}: {value}")


###############################################
# EXTRAER PRODUCTOS DE SUBCATEGORIA
###############################################

def get_products(category_name, url):

    page = 1

    while True:

        page_url = f"{url}?page={page}"

        driver.get(page_url)
        time.sleep(3)

        soup = BeautifulSoup(driver.page_source, "html.parser")

        products = soup.select("li.ajax_block_product")

        if not products:
            break

        for p in products:

            link = p.select_one("a.product_img_link")

            if not link:
                continue

            product_url = link["href"]

            scrape_product(category_name, product_url)

            time.sleep(1.5)

        page += 1


###############################################
# SCRAPER PRINCIPAL
###############################################

menu = get_menu()

for main_category in menu:

    doc.add_heading(main_category, level=1)

    for subcat, link in menu[main_category]:

        print("Analizando:", subcat)

        doc.add_heading(subcat, level=2)

        get_products(subcat, link)


doc.save("catalogo_farmacia_completo.docx")

driver.quit()

print("SCRAPING TERMINADO")