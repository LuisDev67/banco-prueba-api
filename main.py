"""Banco de Pruebas API - Cliente Ligero

Este módulo implementa una pequeña aplicación de escritorio para probar
endpoints HTTP. Proporciona una interfaz gráfica con PySide6 que permite
seleccionar el método HTTP, especificar headers, enviar un cuerpo JSON y
ver la respuesta con formateo automático para JSON.

Clases principales:
- HeaderTableWidget: Tabla editable para pares header:value.
- RequestTab: Pestaña que agrupa controles para realizar una petición.
- ApiTesterWindow: Ventana principal que gestiona pestañas y menú.

Funciones:
- main(): Inicializa la aplicación Qt y muestra la ventana principal.
"""

import json
import sys

import requests
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QColor, QFont, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QGroupBox,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QTableWidget,
    QTableWidgetItem,
    QHBoxLayout,
    QHeaderView,
)

HTTP_METHODS = ["GET", "POST", "PUT", "DELETE"]

APP_STYLESHEET = """
QMainWindow {
    background-color: #1e2530;
}
QWidget {
    background-color: #222a38;
    color: #e8eef7;
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 11pt;
}
QGroupBox {
    border: 1px solid #3b4b66;
    border-radius: 8px;
    margin-top: 12px;
    padding: 10px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
    color: #a6c1ff;
}
QLabel {
    color: #cfd8ff;
}
QLineEdit, QTextEdit, QComboBox, QTableWidget {
    background-color: #2b3548;
    border: 1px solid #3b4b66;
    border-radius: 6px;
    selection-background-color: #5568a8;
    selection-color: #f6f8ff;
}
QHeaderView::section {
    background-color: #2f3a53;
    padding: 6px;
    border: 1px solid #3b4b66;
    color: #e1e8ff;
}
QPushButton {
    background-color: #4c6ef5;
    color: #ffffff;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
}
QPushButton:hover {
    background-color: #607bff;
}
QPushButton:pressed {
    background-color: #3851c6;
}
QTabWidget::pane {
    border: 1px solid #3b4b66;
    border-radius: 8px;
}
QTabBar::tab {
    background: #2b3548;
    color: #cfd8ff;
    padding: 10px 16px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 2px;
}
QTabBar::tab:selected {
    background: #3b4b66;
    color: #ffffff;
}
QTabBar::tab:hover {
    background: #394a6f;
}
QMessageBox {
    background-color: #232c3e;
}
"""


class HeaderTableWidget(QTableWidget):
    """Tabla dinámica para gestionar headers de la petición.

    Proporciona utilidades para añadir, eliminar y serializar los pares
    clave/valor que el usuario establece en la interfaz.
    """
    def __init__(self, parent=None):
        super().__init__(0, 2, parent)
        self.setHorizontalHeaderLabels(["Header", "Value"])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QTableWidget.SelectRows)
        self.setEditTriggers(QTableWidget.AllEditTriggers)

    def add_header(self, name: str = "", value: str = ""):
        """Inserta una fila vacía (o con valores) en la tabla.

        Args:
            name: Nombre de la cabecera (opcional).
            value: Valor de la cabecera (opcional).
        """
        row = self.rowCount()
        self.insertRow(row)
        self.setItem(row, 0, QTableWidgetItem(name))
        self.setItem(row, 1, QTableWidgetItem(value))

    def remove_selected_header(self):
        """Elimina las filas actualmente seleccionadas por el usuario."""
        selected_rows = sorted({item.row() for item in self.selectedItems()}, reverse=True)
        for row in selected_rows:
            self.removeRow(row)

    def get_headers(self) -> dict:
        """Recorre la tabla y devuelve un diccionario con headers válidos.

        Omite filas donde la clave está vacía.
        """
        headers = {}
        for row in range(self.rowCount()):
            key_item = self.item(row, 0)
            value_item = self.item(row, 1)
            if key_item and key_item.text().strip():
                headers[key_item.text().strip()] = value_item.text().strip() if value_item else ""
        return headers


class RequestTab(QWidget):
    """Pestaña que contiene todos los controles para construir y ejecutar
    una petición HTTP y visualizar su respuesta.

    Cada instancia mantiene su propio estado: método seleccionado, URL,
    headers y cuerpo (body). También muestra el resultado en un panel
    inferior con formateo cuando la respuesta es JSON.
    """
    def __init__(self, label: str = "Request", parent=None):
        super().__init__(parent)
        self.request_label = label

        self.method_combo = QComboBox()
        self.method_combo.addItems(HTTP_METHODS)
        self.method_combo.currentTextChanged.connect(self.update_body_availability)

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://api.example.com/resource or http://localhost:8000")

        self.send_button = QPushButton("Enviar")
        self.send_button.clicked.connect(self.send_request)
        # Icon for send action
        try:
            self.send_button.setIcon(QIcon("icons/send.svg"))
            self.send_button.setIconSize(QSize(16, 16))
        except Exception:
            pass

        self.headers_table = HeaderTableWidget()
        self.add_header_button = QPushButton("Añadir Header")
        self.add_header_button.clicked.connect(self.add_header_row)
        try:
            self.add_header_button.setIcon(QIcon("icons/add.svg"))
            self.add_header_button.setIconSize(QSize(14, 14))
        except Exception:
            pass

        self.remove_header_button = QPushButton("Eliminar seleccionado")
        self.remove_header_button.clicked.connect(self.headers_table.remove_selected_header)
        try:
            self.remove_header_button.setIcon(QIcon("icons/remove.svg"))
            self.remove_header_button.setIconSize(QSize(14, 14))
        except Exception:
            pass

        self.body_editor = QTextEdit()
        self.body_editor.setPlaceholderText("Write JSON payload here for POST or PUT requests")
        self.body_editor.setFont(QFont("Courier", 10))

        self.status_label = QLabel("Ready")
        self.response_view = QTextEdit()
        self.response_view.setReadOnly(True)
        self.response_view.setFont(QFont("Courier", 10))

        self.build_ui()
        self.update_body_availability(self.method_combo.currentText())

    def build_ui(self):
        """Construye y organiza los widgets de la pestaña.

        Esta función crea el grupo de control (método, URL, enviar), las
        pestañas de configuración (headers y body) y el panel de resultados.
        """
        main_layout = QVBoxLayout(self)

        control_group = QGroupBox("Control de Peticiones")
        control_layout = QHBoxLayout(control_group)
        control_layout.addWidget(QLabel("Método:"))
        control_layout.addWidget(self.method_combo)
        control_layout.addWidget(QLabel("URL:"))
        control_layout.addWidget(self.url_input)
        control_layout.addWidget(self.send_button)
        main_layout.addWidget(control_group)

        config_tabs = QTabWidget()
        headers_tab = QWidget()
        headers_layout = QVBoxLayout(headers_tab)
        headers_layout.addWidget(self.headers_table)
        header_buttons = QHBoxLayout()
        header_buttons.addWidget(self.add_header_button)
        header_buttons.addWidget(self.remove_header_button)
        header_buttons.addStretch()
        headers_layout.addLayout(header_buttons)
        config_tabs.addTab(headers_tab, "Headers")

        body_tab = QWidget()
        body_layout = QVBoxLayout(body_tab)
        body_layout.addWidget(self.body_editor)
        config_tabs.addTab(body_tab, "Body")

        main_layout.addWidget(config_tabs)

        result_group = QGroupBox("Resultados y Visualización")
        result_layout = QVBoxLayout(result_group)
        result_layout.addWidget(self.status_label)
        result_layout.addWidget(self.response_view)
        main_layout.addWidget(result_group)

        self.setLayout(main_layout)

    def add_header_row(self):
        """Acción asociada al botón 'Añadir Header'."""
        self.headers_table.add_header()

    def update_body_availability(self, method: str):
        """Habilita o deshabilita el editor de body según el método HTTP.

        El editor solo está activo para `POST` y `PUT`.
        """
        enabled = method in {"POST", "PUT"}
        self.body_editor.setEnabled(enabled)
        if not enabled:
            self.body_editor.setToolTip("Body only active for POST and PUT requests")
        else:
            self.body_editor.setToolTip("")

    def send_request(self):
        """Compone y envía la petición HTTP usando `requests`.

        Valida la URL y el JSON del body (si aplica). Captura excepciones
        de red y muestra mensajes claros al usuario en el panel inferior.
        """
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "URL inválida", "Por favor ingrese una URL válida para la petición.")
            return

        method = self.method_combo.currentText()
        headers = self.headers_table.get_headers()
        payload = None

        if method in {"POST", "PUT"}:
            text = self.body_editor.toPlainText().strip()
            if text:
                try:
                    payload = json.loads(text)
                except json.JSONDecodeError as exc:
                    QMessageBox.warning(self, "JSON inválido", f"El cuerpo ingresado no es JSON válido:\n{exc}")
                    return

        self.status_label.setText("Enviando...")
        self.set_status_color("black")
        self.response_view.clear()

        try:
            response = requests.request(method, url, headers=headers, json=payload if payload is not None else None, timeout=10)
            self.show_response(response)
        except requests.exceptions.RequestException as exc:
            self.status_label.setText("Error de red")
            self.set_status_color("red")
            self.response_view.setPlainText(f"Error de red: {exc}")

    def show_response(self, response: requests.Response):
        """Muestra el resultado de la petición en el panel inferior.

        Si la respuesta es JSON, la formatea con indentación para mejor
        legibilidad. También actualiza el estado visual según el código
        HTTP devuelto.
        """
        status_text = f"{response.status_code} {response.reason}"
        self.status_label.setText(status_text)
        if 200 <= response.status_code < 300:
            self.set_status_color("green")
        elif 400 <= response.status_code < 500:
            self.set_status_color("orange")
        else:
            self.set_status_color("red")

        try:
            content = response.json()
            pretty = json.dumps(content, indent=2, ensure_ascii=False)
            self.response_view.setPlainText(pretty)
        except (ValueError, json.JSONDecodeError):
            self.response_view.setPlainText(response.text)

    def set_status_color(self, color_name: str):
        """Aplica color al `status_label` para indicar estado visualmente."""
        self.status_label.setStyleSheet(f"color: {color_name}; font-weight: bold;")


class ApiTesterWindow(QMainWindow):
    """Ventana principal que contiene las pestañas de petición y el menú.

    Gestiona la creación/cierre de pestañas y el menú básico de archivo.
    """
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Banco de Pruebas API - Cliente Ligero")
        self.resize(1000, 700)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_request_tab)

        self.new_request_button = QPushButton("")
        self.new_request_button.setFixedSize(34, 34)
        self.new_request_button.setStyleSheet("QPushButton { font-weight: bold; font-size: 14pt; }")
        try:
            self.new_request_button.setIcon(QIcon("icons/newtab.svg"))
            self.new_request_button.setIconSize(QSize(18, 18))
        except Exception:
            self.new_request_button.setText("+")
        self.new_request_button.setToolTip("Nueva pestaña")
        self.new_request_button.clicked.connect(self.add_request_tab)
        self.tabs.setCornerWidget(self.new_request_button, Qt.TopRightCorner)

        self.setCentralWidget(self.tabs)
        self.add_request_tab()

        self.create_menu()

    def create_menu(self):
        """Construye el menú de la aplicación con acciones básicas."""
        menu = self.menuBar().addMenu("Archivo")
        new_action = QAction("Nueva pestaña", self)
        new_action.triggered.connect(self.add_request_tab)
        menu.addAction(new_action)

        close_action = QAction("Cerrar pestaña", self)
        close_action.triggered.connect(lambda: self.close_request_tab(self.tabs.currentIndex()))
        menu.addAction(close_action)

        exit_action = QAction("Salir", self)
        exit_action.triggered.connect(self.close)
        menu.addAction(exit_action)

    def add_request_tab(self):
        """Añade una nueva pestaña de petición y la selecciona."""
        index = self.tabs.count() + 1
        tab = RequestTab(f"Request {index}")
        self.tabs.addTab(tab, f"Request {index}")
        self.tabs.setCurrentWidget(tab)

    def close_request_tab(self, index: int):
        """Cierra la pestaña en la posición `index`.

        Previene cerrar la última pestaña por usabilidad.
        """
        if self.tabs.count() <= 1:
            QMessageBox.information(self, "Atención", "Debe conservar al menos una pestaña de petición.")
            return
        self.tabs.removeTab(index)


def main():
    """Punto de entrada de la aplicación.

    Inicializa `QApplication`, aplica el stylesheet y muestra la ventana.
    """
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLESHEET)
    window = ApiTesterWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
