# Cliente Ligero para Pruebas de APIs

Aplicación de escritorio desarrollada con PySide6 y requests para probar APIs REST.

## Características

- Selección de método HTTP: GET, POST, PUT, DELETE.
- Ingreso de URL de destino.
- Panel dinámico de headers con tabla editable.
- Editor JSON para body de POST/PUT con validación previa.
- Panel de resultados con código de estado y respuesta formateada.
- Sistema de pestañas para mantener múltiples peticiones abiertas en la misma sesión.
- Manejo de errores y timeouts de red.

## Requisitos

- Python 3.10+ (recomendado)
- `PySide6`
- `requests`

## Instalación

1. Crear un entorno virtual:

```bash
python -m venv .venv
``` 

2. Activar el entorno virtual:

- Windows PowerShell:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```

3. Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Uso

```bash
python main.py
```

## Notas

- El editor de body sólo está habilitado para métodos POST y PUT.
- Si la respuesta es JSON, se muestra con formato `pretty print`.
- El programa captura excepciones de red y muestra mensajes claros sin cerrar la aplicación.
