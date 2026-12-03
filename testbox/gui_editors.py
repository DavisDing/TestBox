"""Desktop input editors that produce ordinary Schema parameter values."""
from __future__ import annotations

import json

from PySide6 import QtCore, QtWidgets


RULE_FIELDS = {
    "required": ("必填", ("fields",)),
    "unique": ("唯一", ("fields",)),
    "type": ("数据类型", ("field", "value_type")),
    "enum": ("允许值", ("field", "values")),
    "range": ("数值范围", ("field", "min", "max")),
    "length": ("文本长度", ("field", "min", "max")),
    "compare": ("两列比较", ("left", "operator", "right")),
    "row_count": ("行数范围", ("min", "max")),
}
FIELD_LABELS = {
    "field": "字段名", "fields": "字段名（换行或逗号分隔）", "value_type": "数据类型",
    "values": "允许值（每行一个文本值，或输入 JSON 数组）", "min": "最小值", "max": "最大值",
    "left": "左列名", "right": "右列名", "operator": "比较条件",
}
CHOICES = {
    "value_type": {"string": "文本", "integer": "整数", "number": "数字", "boolean": "布尔值", "date": "日期", "datetime": "日期时间"},
    "operator": {"eq": "等于", "ne": "不等于", "lt": "小于", "le": "小于或等于", "gt": "大于", "ge": "大于或等于"},
}


def _text_items(text):
    if text.lstrip().startswith("["):
        items = json.loads(text)
        if not isinstance(items, list):
            raise ValueError("请输入列表。")
        return items
    return [item.strip() for line in text.splitlines() for item in line.split(",") if item.strip()]


def _combo(choices):
    combo = QtWidgets.QComboBox()
    for value, label in choices.items():
        combo.addItem(label, value)
    return combo


class ConfigDialog(QtWidgets.QDialog):
    def __init__(self, title, parent):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.form = QtWidgets.QFormLayout(self)
        self.feedback = QtWidgets.QLabel()
        self.feedback.setObjectName("fieldErrorLabel")
        self.feedback.setWordWrap(True)
        self.buttons = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.StandardButton.Ok | QtWidgets.QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.accepted.connect(self._save)
        self.buttons.rejected.connect(self.reject)
        self.result_value = None

    def add_actions(self):
        self.form.addRow(self.feedback)
        self.form.addRow(self.buttons)

    def _save(self):
        try:
            self.result_value = self.values()
        except ValueError as error:
            self.feedback.setText(str(error))
            return
        self.accept()


class RuleDialog(ConfigDialog):
    def __init__(self, parent, rule):
        super().__init__("检查规则", parent)
        self.rule = rule
        self.kind = _combo({key: label for key, (label, _) in RULE_FIELDS.items()})
        self.form.addRow("规则", self.kind)
        self.editors = {}
        for key, label in FIELD_LABELS.items():
            if key in CHOICES:
                editor = _combo(CHOICES[key])
            else:
                editor = QtWidgets.QPlainTextEdit() if key == "values" else QtWidgets.QLineEdit()
            self.form.addRow(label, editor)
            self.editors[key] = editor
        self.severity = _combo({"error": "错误", "warning": "警告"})
        self.form.addRow("严重程度", self.severity)
        self.add_actions()
        self.kind.setCurrentIndex(max(0, self.kind.findData(rule.get("type"))))
        self.severity.setCurrentIndex(max(0, self.severity.findData(rule.get("severity", "error"))))
        for key, editor in self.editors.items():
            if key not in rule:
                continue
            value = rule[key]
            if key in CHOICES:
                editor.setCurrentIndex(editor.findData(value))
            elif isinstance(editor, QtWidgets.QPlainTextEdit):
                editor.setPlainText(json.dumps(value, ensure_ascii=False))
            else:
                editor.setText(json.dumps(value, ensure_ascii=False) if isinstance(value, list) else str(value))
        self.kind.currentIndexChanged.connect(self._sync_fields)
        self._sync_fields()

    def _sync_fields(self):
        fields = RULE_FIELDS[self.kind.currentData()][1]
        for key, editor in self.editors.items():
            self.form.setRowVisible(editor, key in fields)

    def values(self):
        kind = self.kind.currentData()
        result = {"type": kind, "severity": self.severity.currentData()}
        if "id" in self.rule:
            result["id"] = self.rule["id"]
        for key in RULE_FIELDS[kind][1]:
            editor = self.editors[key]
            if key in CHOICES:
                result[key] = editor.currentData()
                continue
            text = editor.toPlainText().strip() if key == "values" else editor.text().strip()
            if key in {"min", "max"}:
                if text:
                    result[key] = text if kind == "range" else int(text)
            elif not text:
                raise ValueError(f"请填写{FIELD_LABELS[key]}。")
            elif key in {"fields", "values"}:
                result[key] = _text_items(text)
                if not result[key]:
                    raise ValueError(f"请填写{FIELD_LABELS[key]}。")
            else:
                result[key] = text
        if kind in {"range", "length", "row_count"} and not ({"min", "max"} & result.keys()):
            raise ValueError("请填写最小值或最大值。")
        return result


class QualityRulesEditor(QtWidgets.QWidget):
    textChanged = QtCore.Signal()

    def __init__(self):
        super().__init__()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.rules = QtWidgets.QListWidget()
        self.rules.setMaximumHeight(110)
        layout.addWidget(self.rules)
        actions = QtWidgets.QHBoxLayout()
        for label, callback in (("添加规则", self._add), ("编辑", self._edit), ("删除", self._remove)):
            button = QtWidgets.QPushButton(label)
            button.clicked.connect(callback)
            actions.addWidget(button)
            if callback == self._add:
                self.add_button = button
                self.setFocusProxy(button)
            elif label == "编辑":
                self.edit_button = button
            elif label == "删除":
                self.remove_button = button
        actions.addStretch()
        toggle = QtWidgets.QPushButton("规则 JSON")
        toggle.setCheckable(True)
        actions.addWidget(toggle)
        layout.addLayout(actions)
        self.raw = QtWidgets.QPlainTextEdit()
        self.raw.setPlaceholderText("粘贴检查规则数组")
        self.raw.hide()
        toggle.toggled.connect(self.raw.setVisible)
        self.raw.textChanged.connect(self._refresh)
        self.raw.textChanged.connect(self.textChanged)
        layout.addWidget(self.raw)
        self.rules.currentRowChanged.connect(self._sync_actions)
        self.rules.itemDoubleClicked.connect(self._edit)
        self._refresh()

    def text(self):
        return self.raw.toPlainText()

    def setText(self, value):
        self.raw.setPlainText(value)

    def _values(self):
        try:
            values = json.loads(self.text() or "[]")
        except ValueError:
            return None
        return values if isinstance(values, list) and all(isinstance(rule, dict) for rule in values) else None

    def _refresh(self):
        self.rules.clear()
        values = self._values()
        if values is None:
            self.rules.addItem("规则 JSON 无效，请打开规则 JSON 修正。")
        elif not values:
            self.rules.addItem("尚未添加规则")
        else:
            for rule in values:
                kind = rule.get("type")
                label = RULE_FIELDS.get(kind, (str(kind), ()))[0] if isinstance(kind, str) else "未知规则"
                subject = rule.get("fields") or rule.get("field") or rule.get("left") or ""
                if isinstance(subject, list):
                    subject = "、".join(map(str, subject))
                self.rules.addItem(f"{label}  {subject}".strip())
        self._sync_actions()

    def _sync_actions(self):
        values = self._values()
        self.add_button.setEnabled(values is not None)
        values = values or []
        row = self.rules.currentRow()
        self.remove_button.setEnabled(0 <= row < len(values))
        self.edit_button.setEnabled(
            self.remove_button.isEnabled() and isinstance(values[row].get("type"), str)
            and values[row]["type"] in RULE_FIELDS
        )

    def _change(self, row=None):
        values = self._values()
        if values is None:
            return
        dialog = RuleDialog(self, {} if row is None else values[row])
        if dialog.exec():
            if row is None:
                row = len(values)
                values.append(dialog.result_value)
            else:
                values[row] = dialog.result_value
            self.setText(json.dumps(values, ensure_ascii=False, indent=2))
            self.rules.setCurrentRow(row)

    def _add(self):
        self._change()

    def _edit(self):
        if self.edit_button.isEnabled():
            self._change(self.rules.currentRow())

    def _remove(self):
        values = self._values()
        if values and self.rules.currentRow() >= 0:
            del values[self.rules.currentRow()]
            self.setText(json.dumps(values, ensure_ascii=False, indent=2))


class ObjectEditor(QtWidgets.QWidget):
    """Edit selected keys with controls while retaining the full JSON object."""

    def __init__(self, caption, fields):
        super().__init__()
        self.caption = caption
        self.fields = fields
        self.raw = QtWidgets.QLineEdit()
        self.textChanged = self.raw.textChanged
        self.raw.hide()
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        actions = QtWidgets.QHBoxLayout()
        button = QtWidgets.QPushButton(f"设置{caption}")
        button.clicked.connect(self._open)
        self.setFocusProxy(button)
        actions.addWidget(button)
        self.summary = QtWidgets.QLabel()
        self.summary.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.summary.setWordWrap(True)
        actions.addWidget(self.summary, 1)
        toggle = QtWidgets.QPushButton("JSON")
        toggle.setCheckable(True)
        toggle.toggled.connect(self.raw.setVisible)
        actions.addWidget(toggle)
        layout.addLayout(actions)
        layout.addWidget(self.raw)
        self.raw.textChanged.connect(self._refresh)

    def text(self):
        return self.raw.text()

    def setText(self, text):
        self.raw.setText(text)

    def _refresh(self):
        try:
            values = json.loads(self.text() or "{}")
            if not isinstance(values, dict):
                raise ValueError
            labels = [label for key, (label, _kind) in self.fields.items() if values.get(key)]
            self.summary.setText("、".join(labels) if labels else ("已配置" if values else ""))
        except ValueError:
            self.summary.setText("JSON 无效")

    def _open(self):
        try:
            initial = json.loads(self.text() or "{}")
            if not isinstance(initial, dict):
                raise ValueError
        except ValueError:
            self.raw.show()
            self.raw.setFocus()
            return
        dialog = ObjectDialog(self.caption, self, self.fields, initial)
        if dialog.exec():
            self.setText(json.dumps(dialog.result_value, ensure_ascii=False) if dialog.result_value else "")


class ObjectDialog(ConfigDialog):
    def __init__(self, caption, parent, fields, initial):
        super().__init__(caption, parent)
        self.initial = initial
        self.editors = []
        for key, (label, kind) in fields.items():
            value = initial
            for part in key.split("."):
                value = value.get(part) if isinstance(value, dict) else None
            control = QtWidgets.QLineEdit()
            if value is not None:
                control.setText(json.dumps(value, ensure_ascii=False) if kind == "list" else str(value))
            if kind == "list":
                control.setPlaceholderText("用逗号分隔多项")
            self.form.addRow(label, control)
            self.editors.append((key, kind, control))
        self.add_actions()

    def values(self):
        import copy

        values = copy.deepcopy(self.initial)
        for key, kind, editor in self.editors:
            text = editor.text().strip()
            parts = key.split(".")
            container = values
            if len(parts) > 1:
                container = values.get(parts[0])
                if container is None and text:
                    container = values.setdefault(parts[0], {})
                if container is None:
                    continue
                if not isinstance(container, dict):
                    raise ValueError("嵌套配置须为 JSON 对象。")
            if text:
                container[parts[-1]] = _text_items(text) if kind == "list" else int(text) if kind == "integer" else text
            else:
                container.pop(parts[-1], None)
                if len(parts) > 1 and not container:
                    values.pop(parts[0], None)
        return values
