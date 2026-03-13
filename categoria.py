import time
import requests
from bs4 import BeautifulSoup
from docx import Document

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


BASE_URL = "https://tienda.farmaciaplazaguipuzcoa.com"


driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
driver.get(BASE_URL)

time.sleep(5)

doc = Document()
doc.add_heading("CATALOGO FARMACIA PLAZA GUIPUZCOA", 0)


###########################################
# EXTRAER MENU
###########################################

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


###########################################
# EXTRAER PRODUCTOS
###########################################

def get_products(category_name, url):

    page = 1

    while True:

        page_url = f"{url}?page={page}"

        driver.get(page_url)

        time.sleep(3)

        soup = BeautifulSoup(driver.page_source,"html.parser")

        products = soup.select(".product-miniature a")

        if not products:
            break

        for p in products:

            product_url = p.get("href")

            scrape_product(category_name,product_url)

        page += 1


###########################################
# EXTRAER PRODUCTO
###########################################

def scrape_product(category, url):

    driver.get(url)

    time.sleep(2)

    soup = BeautifulSoup(driver.page_source,"html.parser")

    name = soup.select_one("h1")
    price = soup.select_one(".price")

    description = soup.select_one("#product-description")

    name = name.text.strip() if name else ""
    price = price.text.strip() if price else ""
    description = description.text.strip() if description else ""

    doc.add_heading(name,level=3)

    doc.add_paragraph(f"Categoria: {category}")
    doc.add_paragraph(f"Precio: {price}")

    if description:
        doc.add_paragraph(description)

    features = soup.select(".product-features dt")

    for f in features:

        key = f.text.strip()
        value = f.find_next("dd").text.strip()

        doc.add_paragraph(f"{key}: {value}")


###########################################
# SCRAPER PRINCIPAL
###########################################

menu = get_menu()

for main_category in menu:

    doc.add_heading(main_category,level=1)

    for subcat,link in menu[main_category]:

        print("Analizando:",subcat)

        doc.add_heading(subcat,level=2)

        get_products(subcat,link)


doc.save("catalogo_farmacia_completo.docx")

driver.quit()

print("SCRAPING TERMINADO")