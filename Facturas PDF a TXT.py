# librerías
import os
import fitz  # PyMuPDF
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
import numpy as np
import cv2
from concurrent.futures import ThreadPoolExecutor
from more_itertools import chunked
import argparse


# Argumentos/paths por defecto (usar rutas relativas; NO hardcodear rutas con datos sensibles)
def parse_args():
    p = argparse.ArgumentParser(description='Convertir PDFs en TXT mediante OCR')
    p.add_argument('-i', '--input-dir', default=os.path.join(os.getcwd()), help='Carpeta raíz donde buscar PDFs (default: current dir)')
    p.add_argument('-o', '--output-txt', default=os.path.join(os.getcwd(), 'TXT'), help='Carpeta de salida para .txt (default: ./TXT)')
    p.add_argument('-d', '--debug-img', default=os.path.join(os.getcwd(), 'debug_img'), help='Carpeta para imágenes de debug (default: ./debug_img)')
    p.add_argument('--tesseract-cmd', default=os.environ.get('TESSERACT_CMD'), help='Ruta al ejecutable tesseract (opcional; puede venir de env var TESSERACT_CMD)')
    return p.parse_args()


args = parse_args()
carpeta_pdf = args.input_dir
carpeta_salida_txt = args.output_txt
carpeta_debug_imagenes = args.debug_img
os.makedirs(carpeta_salida_txt, exist_ok=True)
os.makedirs(carpeta_debug_imagenes, exist_ok=True)

# Ruta explícita del ejecutable Tesseract (si fue pasada como argumento o por env var)
if args.tesseract_cmd:
    pytesseract.pytesseract.tesseract_cmd = args.tesseract_cmd

# Preprocesamiento de imagen
def preprocess_image_advanced(image):
    image = image.convert('L')
    image = image.filter(ImageFilter.MedianFilter(size=3))
    enhancer = ImageEnhance.Contrast(image)
    image = enhancer.enhance(2)
    image = image.filter(ImageFilter.SMOOTH_MORE)
    return image

# Función principal de OCR por PDF
def procesar_pdf_ocr(pdf_path):
    try:
        pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
        texto_total = f"{pdf_name}|"
        doc = fitz.open(pdf_path)

        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=300)  # DPI recomendado
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img = preprocess_image_advanced(img)

            img_path = os.path.join(carpeta_debug_imagenes, f"{pdf_name}_p{i+1}.png")
            img.save(img_path)

            texto = pytesseract.image_to_string(img, lang='spa', config="--psm 11 --oem 1")
            texto_total += texto + "\n"

        doc.close()

        salida_txt = os.path.join(carpeta_salida_txt, f"{pdf_name}.txt")
        with open(salida_txt, "w", encoding="utf-8") as f:
            f.write(texto_total)

        return f"{pdf_name} OK"

    except Exception as e:
        return f"❌ ERROR en {pdf_path}: {str(e)}"

# Buscar archivos PDF en todas las subcarpetas
pdfs = []
for carpeta_actual, _, archivos in os.walk(carpeta_pdf):
    for f in archivos:
        if f.lower().endswith(".pdf"):
            ruta_pdf = os.path.join(carpeta_actual, f)
            ruta_txt = os.path.join(carpeta_salida_txt, f"{os.path.splitext(f)[0]}.txt")
            if not os.path.exists(ruta_txt):
                pdfs.append(ruta_pdf)

print(f"📄 Total archivos pendientes: {len(pdfs)}")

# Procesamiento en batches con control de memoria
batch_size = 20
max_workers = 2

for i, lote in enumerate(chunked(pdfs, batch_size)):
    print(f"🔄 Procesando batch {i+1} con {len(lote)} archivos...")
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        resultados = list(executor.map(procesar_pdf_ocr, lote))
    for r in resultados:
        print(r)
    print(f"✅ Batch {i+1} completado.\n")
