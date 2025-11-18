# Facturas Digitalizadas — Parser

Este repositorio contiene el script `base TXT a XLSX.py` que procesa archivos de texto (OCR) y genera un Excel estructurado con las filas de productos extraídas.

Contenido incluido
- `base TXT a XLSX.py` — script principal de parsing
- `show_head.py` — helper para mostrar las primeras filas del Excel
- `requirements.txt` — dependencias

Qué NO se incluye (privacidad)
- No se suben los archivos `TXT/` con los textos OCR ni los PDFs originales.
- No se suben los archivos Excel de salida ni otros datos sensibles.

Instrucciones rápidas
1. Instala dependencias:

```powershell
python -m pip install -r requirements.txt
```

2. Ejecuta (asegúrate de que la carpeta `TXT/` contenga tus archivos locales; esta carpeta está en `.gitignore` para proteger datos). Usar rutas relativas o pasar argumentos — evita dejar rutas absolutas en los scripts:

```powershell
# ejecutar con valores por defecto (usa ./TXT y ./Facturas_OCR_Estructurado.xlsx)
python "base TXT a XLSX.py"

# o pasar rutas específicas (más seguro que escribir rutas absolutas en el archivo):
python "base TXT a XLSX.py" -i .\TXT -o .\Facturas_OCR_Estructurado.xlsx

# mostrar primeras filas del Excel (por defecto ./Facturas_OCR_Estructurado.xlsx)
python show_head.py

# o especificar archivo
python show_head.py -f .\Facturas_OCR_Estructurado.xlsx
```

3. Crear repositorio en GitHub y empujar (ver instrucciones abajo).

Subir a GitHub sin exponer datos
- Crea el repositorio en GitHub (privado si prefieres).
- Añade el remote y empuja:

```powershell
# reemplaza <your-git-remote-url> con la URL que te da GitHub
git remote add origin <your-git-remote-url>
git branch -M main
git push -u origin main
```

Si quieres que yo genere un `sample/` con filas de ejemplo (sin datos sensibles) para incluir en el repo, puedo crearlo.
