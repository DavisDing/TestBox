from __future__ import annotations

from pathlib import Path
from string import Template

from PySide6 import QtCore, QtGui, QtWidgets


THEME_LABELS = {"light": "白色面板", "dark": "黑色面板", "slate": "蓝灰面板"}
THEMES = {
    "dark": {
        "window": "#1C1C1E", "sidebar": "#252527", "panel": "#2C2C2E", "input": "#202022",
        "thumb": "#555559", "raised": "#38383B", "hover": "#393D47", "pressed": "#434956", "border": "#3C404A",
        "control_border": "#5C6270", "text": "#F5F6FA", "muted": "#B1B7C4", "disabled": "#9196A2",
        "accent": "#8CBFFF", "primary": "#80B6FF", "primary_hover": "#A4CBFF",
        "primary_pressed": "#62A4FB", "on_primary": "#101C2E", "selection": "#263D5A",
        "on_selection": "#DBECFF", "success": "#84DCA9", "success_bg": "#21342B",
        "warning": "#F4CC80", "warning_bg": "#392F20", "danger": "#FFA9AB", "danger_bg": "#41292D",
        "info": "#A8CEFF", "info_bg": "#263750", "abandoned": "#F7B88B", "abandoned_bg": "#3B2E28",
    },
    "light": {
        "window": "#F5F5F7", "sidebar": "#ECECF0", "panel": "#FFFFFF", "input": "#FFFFFF",
        "thumb": "#FFFFFF", "raised": "#E8E9EE", "hover": "#E6EAF1", "pressed": "#D9DFE9", "border": "#DCE0E8",
        "control_border": "#858D9D", "text": "#1B1E27", "muted": "#525B6A", "disabled": "#727A8A",
        "accent": "#0B55AE", "primary": "#0064D8", "primary_hover": "#0C51A5",
        "primary_pressed": "#0A448D", "on_primary": "#FFFFFF", "selection": "#D5E5FD",
        "on_selection": "#133E77", "success": "#17653A", "success_bg": "#E8F5ED",
        "warning": "#774C12", "warning_bg": "#FFF4DC", "danger": "#A12B39", "danger_bg": "#FCECEF",
        "info": "#184F94", "info_bg": "#E8F1FF", "abandoned": "#873F1B", "abandoned_bg": "#FFF0E6",
    },
    "slate": {
        "window": "#202938", "sidebar": "#283447", "panel": "#2B394D", "input": "#222D3D",
        "thumb": "#526681", "raised": "#33455C", "hover": "#3D506A", "pressed": "#465B75", "border": "#495B74",
        "control_border": "#74859E", "text": "#F0F5FF", "muted": "#C2CEE0", "disabled": "#A2B0C3",
        "accent": "#A3CEFF", "primary": "#A3CEFF", "primary_hover": "#B8DAFF",
        "primary_pressed": "#83BBFA", "on_primary": "#14273D", "selection": "#3B5676",
        "on_selection": "#E9F3FF", "success": "#9AE6B9", "success_bg": "#253D38",
        "warning": "#F9D187", "warning_bg": "#41392C", "danger": "#FFB0B7", "danger_bg": "#4A3440",
        "info": "#BADBFF", "info_bg": "#314B67", "abandoned": "#F9C19D", "abandoned_bg": "#46382F",
    },
}

STYLE_TEMPLATE = Template("""
QWidget { color: $text; }
QMainWindow, QStackedWidget#mainStack, QScrollArea, QScrollArea > QWidget > QWidget {
    background-color: $window;
}
QDialog, QMessageBox, QInputDialog, QFileDialog { background-color: $window; color: $text; }
QLabel { background: transparent; }
QToolTip {
    background-color: $raised;
    color: $text;
    border: 1px solid $border;
    border-radius: 6px;
    padding: 6px 10px;
}
#navSidebar {
    background-color: $sidebar;
    border-right: 1px solid $border;
}
#nav {
    background: transparent;
    border: 1px solid transparent;
    border-radius: 9px;
    outline: none;
}
#nav::item {
    color: $muted;
    min-height: 39px;
    padding: 0 10px;
    border: 1px solid transparent;
    border-radius: 8px;
    margin-bottom: 3px;
}
#nav::item:hover { background-color: $hover; color: $text; }
#nav::item:selected {
    background-color: $selection;
    color: $on_selection;
    font-weight: 600;
}
#nav::item:selected:focus { border-color: $accent; }
#pageTitle {
    font-size: ${title_size}pt;
    font-weight: 700;
    color: $text;
}
#brandTitle {
    font-size: ${brand_size}pt;
    font-weight: 700;
}
#mutedText, #fieldKeyLabel {
    color: $muted;
}
#requiredLabel, #fieldErrorLabel {
    color: $danger;
    font-size: 12px;
    font-weight: 600;
}
#fieldErrorLabel {
    margin-top: 2px;
}
#actionText, #runningTitle {
    color: $accent;
    font-weight: 600;
}
#runningTitle {
    font-size: 17px;
    font-weight: 700;
}
#catalogStateText {
    color: $muted;
    font-size: 15px;
    font-weight: 600;
}
#fieldHeader {
    color: $muted;
    font-weight: 600;
    font-size: 12px;
}
#panelTitle {
    font-weight: 700;
    font-size: 14px;
}
#pageNumber {
    font-weight: 600;
    color: $muted;
}
#footerText {
    color: $muted;
    font-size: 11px;
}
#separator {
    color: $border;
}
#tagLabel, #tagLabelMuted, #tagLabelDanger, #tagLabelInfo {
    border-radius: 12px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 600;
}
#tagLabel {
    background-color: $success_bg;
    color: $success;
    border: 1px solid $success;
}
#tagLabelMuted {
    background-color: $raised;
    color: $muted;
    border: 1px solid $border;
}
#tagLabelDanger {
    background-color: $danger_bg;
    color: $danger;
    border: 1px solid $danger;
}
#tagLabelInfo {
    background-color: $info_bg;
    color: $info;
    border: 1px solid $info;
}
#catalogHeading {
    font-size: ${section_size}pt;
    font-weight: 700;
    padding-top: 4px;
}
#catalogPluginHeading {
    color: $muted;
    font-weight: 600;
}
#toolCard {
    min-height: 74px;
    padding: 0;
    background-color: $panel;
    border: 1px solid $border;
    border-radius: 14px;
}
#toolCard:hover { border-color: $control_border; background-color: $raised; }
#toolCard:focus { border-color: $accent; }
#toolCard:pressed { border-color: $accent; background-color: $selection; }
#toolCardTitle { font-size: ${section_size}pt; font-weight: 600; }
#toolCardDesc { color: $muted; }
#favoriteButton {
    min-width: 32px;
    min-height: 32px;
    padding: 0;
    border-radius: 8px;
    background-color: transparent;
    border-color: transparent;
    color: $muted;
    font-size: ${section_size}pt;
}
#favoriteButton:checked { color: $accent; background-color: $selection; }
#favoriteButton:hover { color: $text; background-color: $hover; }
#favoriteButton:focus { border-color: $accent; }
#favoriteButton:pressed { background-color: $pressed; }
#actionBar {
    background-color: $panel;
    border: 1px solid $border;
    border-radius: 12px;
}
#cardPanel, QGroupBox {
    background-color: $panel;
    border: 1px solid $border;
    border-radius: 12px;
}
QGroupBox {
    margin-top: 14px;
    font-weight: 600;
    padding-top: 16px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    padding: 0 6px;
    background-color: transparent;
    color: $muted;
    font-size: 12px;
}
#tipBox {
    background-color: $success_bg;
    border: 1px solid $success;
    border-radius: 10px;
}
#tipTitle {
    color: $success;
    font-weight: 700;
    font-size: 12px;
}
#tipContent {
    color: $success;
    font-size: 11px;
}
QPushButton, QToolButton {
    min-height: 30px;
    padding: 2px 13px;
    border-radius: 8px;
    font-weight: 500;
    background-color: $raised;
    color: $text;
    border: 1px solid $border;
}
QPushButton:hover, QToolButton:hover {
    background-color: $hover;
    border-color: $accent;
}
QPushButton:focus, QToolButton:focus { border-color: $accent; }
QPushButton:pressed, QToolButton:pressed {
    background-color: $pressed;
    border-color: $accent;
}
#primaryButton {
    background-color: $primary;
    color: $on_primary;
    border: 1px solid $primary;
    font-weight: 700;
    border-radius: 8px;
}
#primaryButton:hover {
    background-color: $primary_hover;
    border-color: $primary_hover;
    color: $on_primary;
}
#primaryButton:focus { border-color: $on_primary; }
#primaryButton:pressed {
    background-color: $primary_pressed;
    border-color: $on_primary;
    color: $on_primary;
}
#smallButton {
    min-height: 26px;
    padding: 0 10px;
    font-size: 12px;
    border-radius: 6px;
}
QPushButton:disabled, QToolButton:disabled, #primaryButton:disabled {
    background-color: $raised;
    border-color: $border;
    color: $disabled;
}
#settingsButton {
    background-color: transparent;
    border-color: transparent;
    text-align: left;
    padding-left: 8px;
}
#settingsButton:hover { background-color: $hover; }
#settingsButton:focus { border-color: $accent; }
#settingsButton:pressed { background-color: $pressed; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QDateTimeEdit {
    min-height: 32px;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 1px 10px;
    background-color: $input;
    color: $text;
    selection-background-color: $selection;
    selection-color: $on_selection;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QDateTimeEdit:focus,
QPlainTextEdit:focus, QTextEdit:focus {
    border-color: $accent;
}
QComboBox:on { border-color: $accent; background-color: $raised; }
QComboBox {
    padding-right: 28px;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 25px;
    border: none;
    background: transparent;
}
QComboBox::down-arrow {
    image: url("$chevron");
    width: 11px;
    height: 7px;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QDateEdit:disabled,
QDateTimeEdit:disabled, QPlainTextEdit:disabled, QTextEdit:disabled {
    background-color: $raised;
    color: $disabled;
}
QLineEdit[invalid="true"] {
    border: 1.5px solid $danger;
    background-color: $danger_bg;
    color: $danger;
}
QComboBox QAbstractItemView {
    background-color: $input;
    border: 1px solid $border;
    border-radius: 8px;
    color: $text;
    selection-background-color: $selection;
    selection-color: $on_selection;
    padding: 4px;
}
QPlainTextEdit, QTextEdit {
    border: 1px solid $border;
    border-radius: 8px;
    padding: 8px;
    background-color: $input;
    color: $text;
    selection-background-color: $selection;
    selection-color: $on_selection;
}
#codeOutput, #logOutput {
    font-family: "$mono";
    font-size: 12px;
}
QCheckBox, QRadioButton {
    background: transparent;
    color: $text;
    spacing: 8px;
}
QCheckBox:focus, QRadioButton:focus, QTabBar:focus {
    outline: 1px solid $accent;
}
QCheckBox:disabled, QRadioButton:disabled, QLabel:disabled {
    color: $disabled;
}
QProgressBar {
    background-color: $raised;
    border: 1px solid $border;
    border-radius: 6px;
    text-align: center;
    color: $text;
}
QProgressBar::chunk {
    background-color: $primary;
    border-radius: 5px;
}
QTableWidget, QTableView, QListWidget, QListView, QTreeView, QTreeWidget {
    background-color: $input;
    alternate-background-color: $window;
    border: 1px solid $border;
    border-radius: 10px;
    gridline-color: $border;
    color: $text;
    selection-background-color: $selection;
    selection-color: $on_selection;
}
QListWidget::item:selected {
    background-color: $selection;
    color: $on_selection;
}
QTableView::item { padding: 0 6px; }
QHeaderView {
    background-color: $raised;
    border: none;
}
QHeaderView::section {
    background-color: $raised;
    color: $muted;
    font-weight: 600;
    padding: 8px;
    border: none;
    border-bottom: 1px solid $border;
}
QTableCornerButton::section {
    background-color: $raised;
    border: none;
    border-bottom: 1px solid $border;
}
QTabWidget::pane {
    border: 1px solid $border;
    background-color: $panel;
    border-radius: 8px;
}
QTabBar::tab {
    background-color: $raised;
    color: $muted;
    padding: 7px 14px;
    border: 1px solid transparent;
    border-radius: 6px;
    margin-right: 4px;
}
QTabBar::tab:hover { background-color: $hover; color: $text; }
QTabBar::tab:selected { background-color: $selection; color: $on_selection; }
QTabBar::tab:selected:focus { border-color: $accent; }
QLineEdit QToolButton {
    min-height: 0;
    padding: 0;
    border: none;
    background: transparent;
}
#toolSearch { border-radius: 10px; padding-left: 5px; }
#inputGroup { margin-top: 0; padding: 4px; }
#quietButton, #backButton, #disclosure {
    background-color: transparent;
    border-color: transparent;
    color: $accent;
    padding: 1px 8px;
}
#disclosure { text-align: left; font-weight: 600; }
#quietButton:hover, #backButton:hover, #disclosure:hover { background-color: $hover; }
#quietButton:pressed, #backButton:pressed, #disclosure:pressed { background-color: $pressed; }
#quietButton:focus, #backButton:focus, #disclosure:focus { border-color: $accent; }
#quietButton:disabled, #backButton:disabled, #disclosure:disabled { color: $disabled; }
QMenu, QMenuBar {
    background-color: $panel;
    color: $text;
    border-radius: 8px;
}
QMenu::item:selected, QMenuBar::item:selected {
    background-color: $selection;
    color: $on_selection;
}
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 8px;
    margin: 0;
}
QScrollBar:horizontal {
    border: none;
    background: transparent;
    height: 8px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background: $border;
    min-height: 24px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: $border;
    min-width: 24px;
    border-radius: 4px;
}
QScrollBar::handle:hover {
    background: $muted;
}
QScrollBar::add-line, QScrollBar::sub-line {
    border: none;
    background: none;
}
#statusBannerSuccess, #statusBannerWarning, #statusBannerFailed, #statusBannerAbandoned, #statusBannerCancelled {
    border-radius: 12px;
}
#statusBannerSuccess {
    background-color: $success_bg;
    border: 1px solid $success;
}
#statusBannerWarning {
    background-color: $warning_bg;
    border: 1px solid $warning;
}
#statusBannerFailed, #diagnosticBox {
    background-color: $danger_bg;
    border: 1px solid $danger;
    border-radius: 12px;
}
#statusBannerAbandoned {
    background-color: $abandoned_bg;
    border: 1px solid $abandoned;
}
#statusBannerCancelled {
    background-color: $raised;
    border: 1px solid $border;
}
#resultStatusIcon {
    min-width: 30px;
    min-height: 30px;
    border-radius: 8px;
    background-color: $panel;
    font-size: ${section_size}pt;
    font-weight: 700;
}
#statusSuccess, #statusWarning, #statusFailed, #statusAbandoned, #statusCancelled {
    font-size: ${section_size}pt;
    font-weight: 700;
}
#statusSuccess { color: $success; }
#statusWarning { color: $warning; }
#statusFailed { color: $danger; }
#statusAbandoned { color: $abandoned; }
#statusCancelled { color: $muted; }
#diagnosticTitle {
    color: $danger;
    font-size: 14px;
    font-weight: 700;
}
#diagnosticReason {
    color: $danger;
    font-size: 13px;
    font-weight: 600;
}
#diagnosticAdvice {
    color: $danger;
    font-size: 12px;
}

""")


def build_stylesheet(theme: str, *, text_size: float = 10, high_contrast: bool = False) -> str:
    colors = THEMES[theme].copy()
    if high_contrast:
        colors["border"] = colors["control_border"] = colors["muted"]
    return STYLE_TEMPLATE.substitute(
        colors, title_size=round(text_size * 2, 1), brand_size=round(text_size * 1.32, 1),
        section_size=round(text_size * 1.12, 1),
        mono=QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.FixedFont).family().replace('"', ""),
        chevron=(Path(__file__).parent / "assets" / "chevron-down.png").as_posix(),
    )


def read_theme(settings: QtCore.QSettings) -> str:
    value = settings.value("appearance/theme", "dark")
    return value if isinstance(value, str) and value in THEMES else "dark"


def theme_color(token: str) -> QtGui.QColor:
    application = QtWidgets.QApplication.instance()
    theme = application.property("testboxTheme") if application else "dark"
    return QtGui.QColor(THEMES.get(theme, THEMES["dark"])[token])


def navigation_icon(symbol: str) -> QtGui.QIcon:
    path = QtGui.QPainterPath()
    if symbol == "search":
        path.addEllipse(QtCore.QRectF(2, 2, 10.5, 10.5))
        path.moveTo(11, 11)
        path.lineTo(16, 16)
    elif symbol == "refresh":
        path.arcMoveTo(2, 2, 14, 14, 30)
        path.arcTo(2, 2, 14, 14, 30, 305)
        path.moveTo(15, 1.5)
        path.lineTo(15, 5.5)
        path.lineTo(11, 5.5)
    elif symbol == "tools":
        for x, y in ((2, 2), (10, 2), (2, 10), (10, 10)):
            path.addRoundedRect(QtCore.QRectF(x, y, 6, 6), 1.4, 1.4)
    elif symbol == "history":
        path.addEllipse(QtCore.QRectF(2, 2, 14, 14))
        path.moveTo(9, 5)
        path.lineTo(9, 9)
        path.lineTo(12, 10.5)
    elif symbol == "plugins":
        path.addRoundedRect(QtCore.QRectF(3, 5, 12, 10), 2, 2)
        path.moveTo(6, 5)
        path.lineTo(6, 2)
        path.moveTo(12, 5)
        path.lineTo(12, 2)
        path.moveTo(6, 10)
        path.lineTo(12, 10)
    elif symbol == "running":
        path.addRoundedRect(QtCore.QRectF(2, 2, 14, 14), 3, 3)
        path.moveTo(7, 6)
        path.lineTo(12, 9)
        path.lineTo(7, 12)
        path.closeSubpath()
    else:
        for x, y in ((5.5, 5), (12.5, 13)):
            path.moveTo(2, y)
            path.lineTo(x - 2, y)
            path.moveTo(x + 2, y)
            path.lineTo(16, y)
            path.addEllipse(QtCore.QPointF(x, y), 2, 2)
    icon = QtGui.QIcon()
    for mode, token in ((QtGui.QIcon.Mode.Normal, "muted"), (QtGui.QIcon.Mode.Selected, "on_selection")):
        pen = QtGui.QPen(theme_color(token))
        pen.setWidthF(1.4)
        pen.setCapStyle(QtCore.Qt.PenCapStyle.RoundCap)
        for scale in (1, 2):
            pixmap = QtGui.QPixmap(18 * scale, 18 * scale)
            pixmap.setDevicePixelRatio(scale)
            pixmap.fill(QtCore.Qt.GlobalColor.transparent)
            painter = QtGui.QPainter(pixmap)
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing)
            painter.setPen(pen)
            painter.drawPath(path)
            painter.end()
            icon.addPixmap(pixmap, mode)
    return icon


def apply_theme(application: QtWidgets.QApplication, theme: str) -> None:
    colors = THEMES[theme]
    # Qt 6.10 introduced the native contrast hint. Earlier supported versions
    # use the same base palettes.
    style_hints = application.styleHints()
    hints = style_hints.accessibility() if hasattr(style_hints, "accessibility") else None
    if application.property("testboxTheme") is None:
        system_font = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.GeneralFont)
        application.setStyle("Fusion")
        application.setFont(system_font)
        if hints is not None:
            hints.contrastPreferenceChanged.connect(
                lambda _preference: apply_theme(application, application.property("testboxTheme"))
            )
    palette = QtGui.QPalette()
    roles = {
        "Window": "window", "WindowText": "text", "Base": "input", "AlternateBase": "panel",
        "Text": "text", "Button": "raised", "ButtonText": "text", "ToolTipBase": "raised",
        "ToolTipText": "text", "Highlight": "selection", "HighlightedText": "on_selection",
        "Link": "accent", "LinkVisited": "info", "PlaceholderText": "muted", "Mid": "border",
        "Light": "hover", "Dark": "input", "Shadow": "border", "BrightText": "text",
    }
    for role, token in roles.items():
        palette.setColor(getattr(QtGui.QPalette.ColorRole, role), QtGui.QColor(colors[token]))
    for role in ("WindowText", "Text", "ButtonText", "PlaceholderText"):
        palette.setColor(QtGui.QPalette.ColorGroup.Disabled, getattr(QtGui.QPalette.ColorRole, role), QtGui.QColor(colors["disabled"]))
    application.setProperty("testboxTheme", theme)
    application.setPalette(palette)
    high_contrast = hints is not None and hints.contrastPreference() == QtCore.Qt.ContrastPreference.HighContrast
    application.setProperty("testboxHighContrast", high_contrast)
    application.setStyleSheet(build_stylesheet(
        theme, text_size=max(10, application.font().pointSizeF()), high_contrast=high_contrast,
    ))
    status_tokens = {"SUCCEEDED": "success", "FAILED": "danger", "ABANDONED": "abandoned",
                     "RUNNING": "info", "PENDING": "info"}
    for widget in application.allWidgets():
        if isinstance(widget, QtWidgets.QTableWidget):
            for row in range(widget.rowCount()):
                for column in range(widget.columnCount()):
                    item = widget.item(row, column)
                    status = item.data(QtCore.Qt.ItemDataRole.UserRole) if item else None
                    if widget.objectName() == "taskHistoryTable" and isinstance(status, str):
                        token = status_tokens.get(status, "muted")
                        item.setForeground(QtGui.QColor(colors[token]))
        widget.update()
