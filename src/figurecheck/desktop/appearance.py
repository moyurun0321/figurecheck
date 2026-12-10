"""Native Qt interpretation of FigureCheck's liquid-glass visual materials."""


def glass_stylesheet(dark: bool) -> str:
    colors = ({
        "canvas": "#191c1c", "surface": "#232927", "panel": "#2b322f",
        "shine": "#343e38", "text": "#f0f4f2", "muted": "#b1bdb7",
        "line": "#3b444c", "edge": "#56616c", "accent": "#8cc8f4",
        "soft": "#20374c", "selected": "#344153", "input": "#282e33",
    } if dark else {
        "canvas": "#edf0f0", "surface": "#f5f7f6", "panel": "#fafcfb",
        "shine": "#ffffff", "text": "#202727", "muted": "#586462",
        "line": "#dce2e8", "edge": "#c6d1dc", "accent": "#1267b3",
        "soft": "#e8f3fd", "selected": "#ffffff", "input": "#ffffff",
    })
    stylesheet = """
    QMainWindow, QMainWindow#WorkspaceWindow, QDialog { background: @canvas@; }
    QWidget { color: @text@; }
    QWidget#ControlsSurface {
        background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 @shine@,stop:1 @surface@);
        border-right: 1px solid @edge@;
    }
    QLabel#BrandTitle { color: @text@; font-size: 14pt; font-weight: 650; }
    QLabel#VersionBadge { color: @accent@; background: @soft@; border-radius: 8px; padding: 3px 8px; }
    QLabel#MutedText, QLabel#MutedLabel, QLabel#TableEditStatus { color: @muted@; }
    QLabel#StatusLabel { background: transparent; border: 0; border-top: 1px solid @line@; padding: 12px 0; color: @muted@; }
    QTabWidget::pane { border: 0; background: transparent; margin-top: 12px; }
    QTabBar { background: @surface@; }
    QTabBar::tab {
        background: transparent; color: @muted@; border: 1px solid transparent;
        border-radius: 14px; padding: 7px 11px; margin: 3px 2px;
    }
    QTabBar::tab:selected { color: @accent@; background: @selected@; border: 1px solid @edge@; font-weight: 650; }
    QTabBar::tab:hover:!selected { color: @text@; background: @soft@; }
    QTabBar QToolButton { background: @panel@; color: @text@; border: 1px solid @edge@; border-radius: 6px; }
    QPushButton, QToolButton {
        background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 @shine@,stop:1 @panel@);
        color: @text@; border: 1px solid @edge@; border-radius: 15px; padding: 8px 12px;
    }
    QPushButton:hover, QToolButton:hover { background: @soft@; border-color: @accent@; color: @accent@; }
    QPushButton:pressed, QToolButton:pressed { background: @soft@; border-color: @accent@; }
    QPushButton:focus, QToolButton:focus { border: 2px solid @accent@; padding: 7px 11px; }
    QPushButton#PrimaryButton {
        background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #3288d0,stop:1 #1267b3);
        color: #ffffff; border: 1px solid #0e5b9f; font-weight: 650;
    }
    QPushButton#PrimaryButton:hover { background: #0e5b9f; color: #ffffff; }
    QPushButton:disabled, QToolButton:disabled { color: @muted@; background: @surface@; border-color: @line@; }
    QFrame#ModeSwitch { background: @surface@; border: 1px solid @line@; border-radius: 14px; }
    QPushButton#ModeButton { border: 1px solid transparent; border-radius: 12px; background: transparent; color: @muted@; }
    QPushButton#ModeButton:checked { color: @accent@; background: @selected@; border-color: @edge@; }
    QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox, QTextEdit, QTextBrowser, QListWidget {
        background: @input@; color: @text@; border: 1px solid @edge@; border-radius: 8px;
        selection-background-color: @soft@; selection-color: @text@;
    }
    QComboBox:hover, QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover { border-color: @accent@; }
    QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus { border: 1px solid @accent@; }
    QComboBox QAbstractItemView { background: @input@; color: @text@; border: 1px solid @edge@; selection-background-color: @soft@; }
    QComboBox QAbstractItemView::item { padding: 7px 9px; border-radius: 5px; }
    QGroupBox {
        background: transparent; color: @text@; border: 0; border-top: 1px solid @line@;
        border-radius: 0; margin-top: 14px; padding: 14px 0 10px; font-weight: 600;
    }
    QGroupBox::title { color: @text@; subcontrol-origin: margin; left: 0; padding: 0 8px 0 0; }
    QCheckBox, QRadioButton { color: @text@; spacing: 9px; padding: 2px 0; }
    QCheckBox:disabled, QRadioButton:disabled { color: @muted@; }
    QFrame#InspectorCard { border: 0; border-top: 1px solid @line@; border-radius: 0; background: transparent; }
    QToolBar#WorkspaceToolbar, QWidget#SpreadsheetToolbar, QWidget#FormulaToolbar {
        background: @surface@; border: 0; border-bottom: 1px solid @line@; padding: 6px;
    }
    QDockWidget { background: @surface@; color: @text@; }
    QDockWidget::title { background: @panel@; color: @text@; border-bottom: 1px solid @line@; padding: 7px; }
    QTableWidget#SpreadsheetTable {
        background: @input@; alternate-background-color: @surface@; color: @text@;
        border: 1px solid @edge@; border-radius: 8px; gridline-color: @line@;
        selection-background-color: @soft@; selection-color: @text@;
    }
    QHeaderView::section { background: @surface@; color: @muted@; border: 0; border-right: 1px solid @line@; border-bottom: 1px solid @line@; padding: 8px; }
    QTableCornerButton::section { background: @surface@; border: 1px solid @line@; }
    QLineEdit#FormulaBar { border: 0; border-radius: 0; background: @input@; }
    QMenu, QToolTip { background: @panel@; color: @text@; border: 1px solid @edge@; border-radius: 8px; padding: 5px; }
    QMenu::item { padding: 8px 18px; border-radius: 5px; }
    QMenu::item:selected { color: @accent@; background: @soft@; }
    QSlider::groove:horizontal { height: 6px; background: @line@; border-radius: 3px; }
    QSlider::sub-page:horizontal { background: @accent@; border-radius: 3px; }
    QSlider::handle:horizontal { background: @selected@; border: 2px solid @accent@; border-radius: 9px; width: 18px; height: 18px; margin: -7px 0; }
    QSplitter::handle { background: @line@; }
    QScrollBar::handle:vertical { background: @edge@; border-radius: 4px; }
    QProgressBar { border: 0; background: @line@; border-radius: 4px; }
    QProgressBar::chunk { background: @accent@; border-radius: 4px; }
    QLabel#ModeDialogTitle { color: @text@; font-size: 20pt; font-weight: 650; }
    QLabel#ModeDialogSubtitle, QLabel#StartupStatus { color: @muted@; }
    QPushButton#ModeChoiceButton { background: @panel@; color: @text@; border: 1px solid @edge@; border-radius: 8px; padding: 16px; text-align: left; }
    QPushButton#ModeChoiceButton:hover { background: @soft@; border-color: @accent@; }
    """
    for key, value in colors.items():
        stylesheet = stylesheet.replace(f"@{key}@", value)
    return stylesheet


def glass_toolbar_stylesheet(dark: bool) -> str:
    panel, line, text, soft = (("#2b3036", "#56616c", "#f0f4f2", "#20374c") if dark
                              else ("#fafbfc", "#c6d1dc", "#58626c", "#e8f3fd"))
    return f"""
        QToolButton {{ background: {panel}; color: {text}; border: 1px solid {line};
                      border-radius: 14px; font-size: 14pt; padding-bottom: 2px; }}
        QToolButton:hover {{ background: {soft}; }}
        QToolButton:pressed {{ background: {soft}; border-color: {text}; }}
    """
