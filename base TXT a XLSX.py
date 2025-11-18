import os
import re
import pandas as pd
import argparse

# Configuración de rutas
# Rutas por defecto relativas al repositorio (no usar rutas absolutas con datos sensibles)
carpeta_txt = os.path.join(os.getcwd(), 'TXT')
excel_salida = os.path.join(os.getcwd(), 'Facturas_OCR_Estructurado.xlsx')


def parse_args():
    p = argparse.ArgumentParser(description='Parsear archivos TXT de facturas y generar Excel estructurado')
    p.add_argument('--input-dir', '-i', default=carpeta_txt, help='Carpeta con archivos .txt (default: ./TXT)')
    p.add_argument('--output', '-o', default=excel_salida, help='Archivo Excel de salida (default: ./Facturas_OCR_Estructurado.xlsx)')
    return p.parse_args()


def parse_numero_entero(s):
    if s is None:
        return None
    t = str(s).strip()
    if not t:
        return None
    # Eliminar separadores de miles y decimales (coma y punto)
    t = t.replace('.', '').replace(',', '').replace(' ', '')
    try:
        return int(t)
    except Exception:
        return None


def es_linea_numerica(s):
    if s is None:
        return False
    return bool(re.match(r'^\s*[0-9]+(?:[.,][0-9]+)?\s*$', s))


datos = []

args = parse_args()
carpeta_txt = args.input_dir
excel_salida = args.output

for archivo in os.listdir(carpeta_txt):
    if not archivo.lower().endswith('.txt'):
        continue
    ruta_txt = os.path.join(carpeta_txt, archivo)
    with open(ruta_txt, 'r', encoding='utf-8') as f:
        lineas = [l.rstrip('\n') for l in f]

    # Encontrar todos los índices donde aparece el numero de factura con patrón N + 5 dígitos (ej. N21657)
    facturas_idxs = []  # lista de tuples (index, factura_string)
    for i, linea in enumerate(lineas):
        m = re.search(r'\bN\d{5}\b', linea)
        if m:
            facturas_idxs.append((i, m.group(0)))

    # Si no se encuentra ninguna factura, intentamos buscar patrón más laxo (N seguido de 4-6 dígitos)
    if not facturas_idxs:
        for i, linea in enumerate(lineas):
            m = re.search(r'\bN\d{4,6}\b', linea)
            if m:
                facturas_idxs.append((i, m.group(0)))

    # Si sigue vacío, añadimos una entrada genérica para procesar todo el archivo
    if not facturas_idxs:
        facturas_idxs.append((0, 'NoEncontrada'))

    # recorrer cada bloque de factura
    for n, (start_line_idx, factura_token) in enumerate(facturas_idxs):
        start = start_line_idx + 1
        end = facturas_idxs[n+1][0] if n+1 < len(facturas_idxs) else len(lineas)

        nombre_archivo_sin_ext = os.path.splitext(archivo)[0]

        # recorrer líneas dentro de la factura buscando productos
        i = start
        while i < end:
            linea = lineas[i]
            um = re.match(r'^\s*(\d{1,3})\s+UN\b', linea, re.IGNORECASE)
            if um:
                unidades = int(um.group(1))
                # recolectar elementos (números y textos) hasta la siguiente unidad o factura
                items = []  # list of tuples ('num'|'text', original_line, parsed_int_or_none)
                p = i + 1
                while p < end:
                    l = lineas[p].strip()
                    if l == '':
                        p += 1
                        continue
                    # detener si aparece nueva unidad o próxima factura
                    if re.match(r'^\d{1,3}\s+UN\b', l, re.IGNORECASE) or re.search(r'\bN\d{4,6}\b', l):
                        break
                    if es_linea_numerica(l):
                        items.append(('num', l, parse_numero_entero(l)))
                    else:
                        items.append(('text', l, None))
                    p += 1

                # heurísticas para asignar precio y monto
                precio = None
                monto = None
                descripcion = ''

                nums = [t for t in items if t[0] == 'num']
                texts = [t[1] for t in items if t[0] == 'text']

                # funcion de comparación aproximada
                def approx_eq(a, b, tol=0.02):
                    if a is None or b is None:
                        return False
                    return abs(a * unidades - b) <= max(1, tol * b)

                # intentar emparejar numero de precio y monto por multiplicación
                paired = False
                for i_num, a in enumerate(nums):
                    for j_num, b in enumerate(nums[i_num+1:], start=i_num+1):
                        if a[2] is None or b[2] is None:
                            continue
                        # probar ambos órdenes: a->precio, b->monto o viceversa
                        if approx_eq(a[2], b[2]):
                            # preferir precio menor o igual
                            if a[2] <= b[2]:
                                precio = a[2]
                                monto = b[2]
                            else:
                                precio = b[2]
                                monto = a[2]
                            paired = True
                            break
                    if paired:
                        break

                # si no hay emparejamiento por multiplicación, usar primera y segunda num con lógica precio<=monto
                if not paired and len(nums) >= 2:
                    a = nums[0][2]
                    b = nums[1][2]
                    if a is not None and b is not None:
                        if a <= b:
                            precio = a
                            monto = b
                        else:
                            precio = b
                            monto = a

                # si solo hay un numero, asumir precio y calcular monto
                if not precio and len(nums) == 1:
                    precio = nums[0][2]
                    if precio is not None:
                        monto = precio * unidades

                # descripción: preferir textos que aparecen cerca del par (entre numeros o justo después)
                if texts:
                    descripcion = ' '.join(texts).strip()
                else:
                    # si no hay textos, intentar tomar la línea antes de la unidad si no es numérica
                    if i > 0:
                        prev = lineas[i-1].strip()
                        if prev and not es_linea_numerica(prev):
                            descripcion = prev
                # Si aún no hay descripción, buscar texto en un rango cercano (fallback)
                if not descripcion:
                    nearby = []
                    # buscar hasta 4 líneas hacia atrás
                    for b in range(max(start, i-4), i):
                        s = lineas[b].strip()
                        if s and not es_linea_numerica(s) and not re.search(r'\bN\d{4,6}\b', s):
                            nearby.append(s)
                    # buscar hasta 4 líneas hacia adelante desde p
                    for fwd in range(p, min(end, p+4)):
                        s = lineas[fwd].strip()
                        if s and not es_linea_numerica(s) and not re.search(r'\bN\d{4,6}\b', s) and not re.match(r'^\d{1,3}\s+UN\b', s, re.IGNORECASE):
                            nearby.append(s)
                    if nearby:
                        descripcion = ' '.join(nearby).strip()

                fila = {
                    'NumeroFactura': factura_token,
                    'NombreArchivo': nombre_archivo_sin_ext,
                    'Unidades': unidades,
                    'PrecioUnitario': precio,
                    'Monto': monto,
                    'Descripcion': descripcion
                }
                datos.append(fila)

                # continuar desde p (siguiente bloque)
                i = p
            else:
                i += 1

# Crear dataframe y guardar
if datos:
    df = pd.DataFrame(datos, columns=['NumeroFactura', 'NombreArchivo', 'Unidades', 'PrecioUnitario', 'Monto', 'Descripcion'])
else:
    df = pd.DataFrame(columns=['NumeroFactura', 'NombreArchivo', 'Unidades', 'PrecioUnitario', 'Monto', 'Descripcion'])
# Limpiar y normalizar columnas antes de guardar
if 'Descripcion' in df.columns:
    df['Descripcion'] = df['Descripcion'].fillna('').astype(str).str.strip().replace('\s+', ' ', regex=True)

# Convertir a enteros con tipo nullable Int64 cuando sea posible
for col in ['Unidades', 'PrecioUnitario', 'Monto']:
    if col in df.columns:
        try:
            df[col] = df[col].astype('Int64')
        except Exception:
            # si falla (por datos no convertibles), dejar como está
            pass

df.to_excel(excel_salida, index=False)
print(f"Archivo Excel guardado en: {excel_salida}")
