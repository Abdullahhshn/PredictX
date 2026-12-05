LIGHT_THEME_QSS = """
QMainWindow, QWidget {
    background-color: #f1f5f9;
    color: #0f172a;
    font-family: 'Segoe UI', sans-serif;
    font-size: 13px;
}

QFrame#Card {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
}

QLabel#CardTitle {
    color: #475569;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
}

QLabel#CardValue {
    color: #0f172a;
    font-size: 21px;
    font-weight: 800;
}

QPushButton {
    background-color: #0284c7;
    color: #ffffff;
    border: none;
    padding: 7px 15px;
    border-radius: 7px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #0369a1;
}

QComboBox, QLineEdit {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 6px 10px;
    color: #0f172a;
}

QTabWidget::pane {
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    background-color: #ffffff;
}

QTabBar::tab {
    background-color: #e2e8f0;
    color: #334155;
    padding: 8px 16px;
    border: 1px solid #cbd5e1;
    border-bottom: none;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    margin-right: 4px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #ffffff;
    color: #0284c7;
}

QTableWidget {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    gridline-color: #e2e8f0;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    selection-background-color: #e0f2fe;
    selection-color: #0f172a;
}

QHeaderView::section {
    background-color: #f8fafc;
    color: #334155;
    padding: 7px;
    border: none;
    border-bottom: 1px solid #cbd5e1;
    font-weight: 700;
}
"""