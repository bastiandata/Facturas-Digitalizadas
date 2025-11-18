import pandas as pd
import argparse

def parse_args():
    p = argparse.ArgumentParser(description='Mostrar las primeras filas del Excel generado por el parser')
    p.add_argument('--file', '-f', default='Facturas_OCR_Estructurado.xlsx', help='Archivo Excel de salida (default: ./Facturas_OCR_Estructurado.xlsx)')
    return p.parse_args()

args = parse_args()
fp = args.file
try:
    df = pd.read_excel(fp)
    print(df.head(20).to_string(index=False))
except Exception as e:
    print('ERROR leyendo Excel:', e)
