"""Schema-declared asynchronous parsing preview; all parsing stays in Host."""
from __future__ import annotations
import json
from threading import Event
from PySide6 import QtCore, QtWidgets
from testbox.core.runtime import Runtime
from testbox.gui_controls import disclosure_button


OPTION_DEFAULTS = {
    "format": "auto", "encoding": "utf-8-sig", "record_separator": "auto", "quotechar": '"',
    "header_row": 1, "start_row": 0, "has_header": True,
}


class PreviewSignals(QtCore.QObject):
    finished = QtCore.Signal(str, object)


class PreviewWorker(QtCore.QRunnable):
    def __init__(self, root, command, params):
        super().__init__()
        self.root, self.command, self.params = root, command, params
        self.signals = PreviewSignals()
        self.cancel_event = Event()

    def run(self):
        try:
            runtime = Runtime(self.root)
            try:
                task, result = runtime.run(self.command, self.params, cancel_event=self.cancel_event)
                self.signals.finished.emit(task, result)
            finally:
                runtime.close()
        except Exception as error:
            self.signals.finished.emit("", {"error": str(error)})


class ParsingPreviewPanel(QtWidgets.QGroupBox):
    """Editors synchronize options back to the command's existing Schema form."""
    taskRequested = QtCore.Signal(str)
    busyChanged = QtCore.Signal(bool)

    def __init__(self, runtime, root, form, metadata, parent=None):
        super().__init__(parent)
        self.setObjectName("inputGroup")
        self.setAccessibleName("解析预览")
        self.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)
        self.runtime, self.root, self.form, self.metadata = runtime, root, form, metadata
        self.worker = None
        self.editors = []
        self.source_settings = []
        self.last_task_id = ""
        self.revision = 0
        self.request_revision = -1
        self.syncing = False
        self._disposed = False
        layout = QtWidgets.QVBoxLayout(self)
        self.sources = QtWidgets.QTabWidget()
        self.sources.setSizePolicy(QtWidgets.QSizePolicy.Policy.Preferred, QtWidgets.QSizePolicy.Policy.Maximum)
        self.sources.setDocumentMode(True)
        self.sources.tabBar().setDrawBase(False)
        self.sources.tabBar().setAutoHide(True)
        layout.addWidget(self.sources)
        try:
            initial = form.get_values()
        except ValueError:
            initial = {}
        for source in metadata.get("sources", []):
            pane = QtWidgets.QWidget()
            pane_layout = QtWidgets.QVBoxLayout(pane)
            pane_layout.setContentsMargins(0, 4, 0, 0)
            toolbar = QtWidgets.QHBoxLayout()
            settings_toggle = disclosure_button("解析设置")
            toolbar.addWidget(settings_toggle)
            button = QtWidgets.QPushButton(f"预览{source.get('label', '输入')}")
            toolbar.addWidget(button)
            toolbar.addStretch()
            pane_layout.addLayout(toolbar)
            settings = QtWidgets.QWidget()
            settings.hide()
            fields = QtWidgets.QFormLayout(settings)
            pane_layout.addWidget(settings)
            settings_toggle.toggled.connect(settings.setVisible)
            options = initial.get(source.get("options", ""), {}) or {}
            editors = {}
            formats = QtWidgets.QComboBox()
            formats.addItems(["auto", "csv", "tsv", "txt", "json", "jsonl", "ndjson", "xlsx", "xlsm", "sql", "fixed"])
            formats.setCurrentText(options.get("format", "auto"))
            editors["format"] = formats
            fields.addRow("文件格式", formats)
            for key, label, placeholder in (("encoding", "编码", "utf-8-sig / gb18030"),
                    ("delimiter", "列分隔符", r"自动/格式默认；可填 , | || \t"),
                    ("record_separator", "记录换行/分隔符", r"auto / \n / \r\n / 自定义"),
                    ("quotechar", "引用符", '默认 "；可设空'),
                    ("sheet", "Excel 工作表", "留空使用活动工作表"),
                    ("sheets", "批量工作表", 'all 或 JSON 数组，如 ["客户","订单"]；与单Sheet互斥'),
                    ("widths", "定宽字段宽度", "JSON 数组，如 [10,20,12]"),
                    ("width_unit", "定宽计量", "characters 或 bytes"),
                    ("columns", "无表头字段名", 'JSON 数组，如 ["编号","姓名","金额"]'),
                    ("json_path", "JSON 数据路径", "data.rows，留空使用根对象")):
                default = OPTION_DEFAULTS.get(key, "")
                value = options.get(key, default)
                editor = QtWidgets.QLineEdit((json.dumps(value, ensure_ascii=False) if isinstance(value, list) else str(value)).replace("\r",r"\r").replace("\n",r"\n").replace("\t",r"\t"))
                editor.setPlaceholderText(placeholder)
                editors[key] = editor
                fields.addRow(label, editor)
            for key, label, default in (("header_row", "表头行（1起）", 1), ("start_row", "数据起始行（0为自动）", 0)):
                editor = QtWidgets.QSpinBox()
                editor.setRange(0 if key == "start_row" else 1, 1_000_000)
                editor.setValue(options.get(key, default))
                editors[key] = editor
                fields.addRow(label, editor)
            header = QtWidgets.QCheckBox("包含表头")
            header.setChecked(options.get("has_header", True))
            editors["has_header"] = header
            fields.addRow("表头模式", header)
            button.clicked.connect(lambda _checked=False, s=source, e=editors: self.preview(s, e))
            self.sources.addTab(pane, source.get("label", "输入"))
            self.editors.append((source, editors, button))
            self.source_settings.append((source, settings_toggle, settings))
            for editor in editors.values():
                signal = editor.currentTextChanged if isinstance(editor, QtWidgets.QComboBox) else editor.textChanged if isinstance(editor, QtWidgets.QLineEdit) else editor.valueChanged if isinstance(editor, QtWidgets.QSpinBox) else editor.toggled
                signal.connect(self._changed)
        self.status = QtWidgets.QLabel("尚未预览")
        self.status.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.setObjectName("mutedText")
        layout.addWidget(self.status)
        result_actions = QtWidgets.QHBoxLayout()
        self.result_details = QtWidgets.QPushButton("来源位置与解析详情")
        self.result_details.setObjectName("quietButton")
        self.result_details.setCheckable(True)
        self.result_details.hide()
        self.task_button = QtWidgets.QPushButton("查看任务")
        self.task_button.setObjectName("quietButton")
        self.task_button.hide()
        self.task_button.clicked.connect(lambda: self.taskRequested.emit(self.last_task_id))
        self.cancel_button = QtWidgets.QPushButton("取消预览")
        self.cancel_button.hide()
        self.cancel_button.clicked.connect(self.cancel)
        result_actions.addWidget(self.result_details)
        result_actions.addWidget(self.task_button)
        result_actions.addWidget(self.cancel_button)
        result_actions.addStretch()
        layout.addLayout(result_actions)
        self.batch_items = []
        self.item_selector = QtWidgets.QComboBox()
        self.item_selector.setVisible(False)
        self.item_selector.currentIndexChanged.connect(self._select_batch_item)
        layout.addWidget(self.item_selector)
        self.table = QtWidgets.QTableWidget()
        self.table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(max(34, self.fontMetrics().height() + 14))
        self.table.horizontalHeader().setDefaultAlignment(QtCore.Qt.AlignmentFlag.AlignVCenter | QtCore.Qt.AlignmentFlag.AlignLeft)
        self.table.setMinimumHeight(160)
        self.table.setMaximumHeight(300)
        self.table.hide()
        layout.addWidget(self.table)
        self.raw = QtWidgets.QPlainTextEdit()
        self.raw.setReadOnly(True)
        self.raw.setMaximumHeight(140)
        self.raw.hide()
        self.result_details.toggled.connect(self.raw.setVisible)
        layout.addWidget(self.raw)
        for source, editors, _button in self.editors:
            if source.get("options") in form.fields:
                _kind, widget = form.fields[source["options"]]
                widget.textChanged.connect(lambda text, e=editors: self._sync_options(text, e))
        # Source/normalization changes also invalidate the previous preview.
        for _kind, widget in form.fields.values():
            target = getattr(widget, "line_edit", widget)
            for name in ("textChanged", "valueChanged", "currentTextChanged", "toggled"):
                signal = getattr(target, name, None)
                if signal is not None:
                    signal.connect(self._changed)
                    break
        for selector, _keys in form.source_groups:
            selector.currentIndexChanged.connect(self._changed)
        self._sync_source_settings()

    def _sync_source_settings(self):
        active = self.form._active_keys()
        for source, toggle, settings in self.source_settings:
            visible = source.get("options") in active
            toggle.setVisible(visible)
            settings.setVisible(visible and toggle.isChecked())

    def set_primary_preview(self):
        for _source, _editors, button in self.editors:
            button.hide()

    def dispose(self):
        self._disposed = True
        self.hide()
        self.setEnabled(False)
        if self.worker is None:
            self.deleteLater()

    def _sync_options(self, text, editors):
        if self.syncing:
            return
        try:
            options = json.loads(text) if text.strip() else {}
            if not isinstance(options, dict):
                return
        except ValueError:
            return
        for name, editor in editors.items():
            default = OPTION_DEFAULTS.get(name, "")
            value = options.get(name, default)
            blocker = QtCore.QSignalBlocker(editor)
            if isinstance(editor, QtWidgets.QComboBox):
                editor.setCurrentText(str(value))
            elif isinstance(editor, QtWidgets.QLineEdit):
                editor.setText((json.dumps(value, ensure_ascii=False) if isinstance(value, list) else str(value)).replace("\r",r"\r").replace("\n",r"\n").replace("\t",r"\t"))
            elif isinstance(editor, QtWidgets.QSpinBox) and isinstance(value, int):
                editor.setValue(value)
            elif isinstance(editor, QtWidgets.QCheckBox):
                editor.setChecked(bool(value))
            del blocker

    def _changed(self, *_args):
        self._sync_source_settings()
        if self.syncing:
            return
        self.revision += 1
        if self.worker or self.last_task_id:
            self.status.setText("配置或输入已改变，旧预览已失效，请重新预览")
        else:
            self.status.setText("尚未预览")
        self._clear_results()

    def _clear_results(self):
        self.table.setRowCount(0)
        self.table.hide()
        self.result_details.setChecked(False)
        self.result_details.hide()
        self.task_button.hide()
        self.raw.clear()
        self.batch_items = []
        self.item_selector.clear()
        self.item_selector.setVisible(False)

    def apply_options(self):
        values = self.form.get_values()
        updates = {}
        for source, editors, _button in self.editors:
            key = source.get("options")
            if not key:
                continue
            options = dict(values.get(key) or {})
            direct_text = bool(values.get(source.get("text", ""))) and not values.get(source.get("input", ""))
            for name, editor in editors.items():
                if direct_text:
                    continue
                if isinstance(editor, QtWidgets.QComboBox):
                    value = editor.currentText()
                elif isinstance(editor, QtWidgets.QLineEdit):
                    value = editor.text()
                elif isinstance(editor, QtWidgets.QSpinBox):
                    value = editor.value()
                else:
                    value = editor.isChecked()
                if name in {"delimiter", "sheet", "sheets", "widths", "width_unit", "columns", "json_path"} and value == "":
                    options.pop(name, None)
                else:
                    if name in {"widths", "columns"} or (name == "sheets" and value != "all"):
                        try:
                            value = json.loads(value)
                        except ValueError:
                            raise ValueError(f"{name} 必须为有效 JSON 数组") from None
                    if name in options or value != OPTION_DEFAULTS.get(name):
                        options[name] = value
            if not direct_text:
                updates[key] = options
        self.syncing = True
        try:
            self.form.set_values(updates)
        finally:
            self.syncing = False
        return self.form.get_values()

    def preview(self, source, editors):
        if self.worker is not None:
            return
        try:
            values = self.apply_options()
            params = {"options": values.get(source.get("options", ""), {}), "sample_rows":20}
            if values.get(source.get("input", "")):
                params["input"] = values[source["input"]]
            plural_key = "inputs" if source.get("input") == "input" else source.get("input", "") + "_inputs"
            plural = source.get("inputs") or plural_key
            if plural and values.get(plural):
                params["inputs"] = values[plural]
            if values.get(source.get("text", "")):
                params["text"] = values[source["text"]]
            if source.get("normalize"):
                params["normalize"] = values.get(source["normalize"], {})
            if source.get("mode"):
                params["input_mode"] = values.get(source["mode"], "sql")
            if "sql_column" in values:
                params["sql_column"] = values["sql_column"]
            if not any(params.get(key) for key in ("input", "inputs", "text")):
                raise ValueError("请先选择文件或粘贴 SQL。")
            command = self.metadata["command"]
            self.run_preview(command, self.runtime.validate_params(command, params))
        except Exception as error:
            self._clear_results()
            self.status.setText(f"预览未启动：{error}")

    def run_preview(self, command, params):
        if self.worker is not None:
            return
        self._clear_results()
        self.sources.setVisible(bool(self.sources.count()))
        self.worker = PreviewWorker(self.root, command, params)
        self.request_revision = self.revision
        self.worker.signals.finished.connect(self._finished)
        for _source, _editors, button in self.editors:
            button.setEnabled(False)
        self.busyChanged.emit(True)
        self.cancel_button.setEnabled(True)
        self.cancel_button.show()
        self.status.setText("正在解析…")
        QtCore.QThreadPool.globalInstance().start(self.worker)

    def cancel(self):
        if self.worker:
            self.worker.cancel_event.set()
            self.cancel_button.setEnabled(False)
            self.status.setText("正在取消预览…")

    @QtCore.Slot(str, object)
    def _finished(self, task, result):
        self.worker = None
        if self._disposed:
            self.deleteLater()
            return
        self.busyChanged.emit(False)
        self.cancel_button.hide()
        for _s, _e, button in self.editors:
            button.setEnabled(True)
        self.last_task_id = task
        self.task_button.setVisible(bool(task))
        if self.request_revision != self.revision:
            self.status.setText("输入或配置在解析期间已改变，本次预览已失效（任务已记录），请重新预览")
            return
        if not isinstance(result, dict) and result.status == "cancelled":
            self.status.setText("预览已取消")
            return
        if isinstance(result, dict) or (result.status != "success" and not result.data.get("batch")):
            message = result.get("error") if isinstance(result, dict) else result.message
            self.status.setText(f"解析失败：{message}；任务 {task or '未创建'}")
            return
        data = result.data
        self.status.setText(f"{result.message}；任务 {task}")
        if data.get("batch"):
            self.batch_items = data["items"]
            blocker = QtCore.QSignalBlocker(self.item_selector)
            self.item_selector.clear()
            for item in self.batch_items:
                unit = item.get("input") or {}
                label = {"success": "成功", "failed": "失败", "unmatched": "未配对"}.get(item["status"], item["status"])
                self.item_selector.addItem(f"{item['index']}. {unit.get('name','')} / {unit.get('sheet','')} — {label}")
            self.item_selector.setVisible(True)
            del blocker
            self._select_batch_item(0)
            return
        self.batch_items = []
        self.item_selector.clear()
        self.item_selector.setVisible(False)
        self._render_data(data)
        warnings = "；".join(result.warnings)
        self.status.setText(f"{result.message}；任务 {task}" + (f"；注意：{warnings}" if warnings else ""))

    def _select_batch_item(self, index):
        self.table.setRowCount(0)
        self.table.hide()
        self.raw.clear()
        if not 0 <= index < len(self.batch_items):
            return
        item = self.batch_items[index]
        self.result_details.show()
        self.raw.setPlainText(json.dumps(item, ensure_ascii=False, indent=2)[:20000])
        if not item.get("preview_file"):
            return
        try:
            path = self.runtime.get_task_artifact_path(self.last_task_id, item["preview_file"])
            if path.stat().st_size > 8 * 1024 * 1024:
                raise ValueError("预览产物超过显示限制")
            data = json.loads(path.read_text(encoding="utf-8"))
            self._render_data(data)
        except Exception as error:
            self.raw.setPlainText(f"无法显示该项预览：{error}")

    def _render_data(self, data):
        columns, rows = data.get("columns", []), data.get("rows", [])
        self.table.setVisible(bool(columns))
        self.result_details.show()
        self.table.setColumnCount(len(columns))
        self.table.setHorizontalHeaderLabels([str(column) for column in columns])
        self.table.setRowCount(min(len(rows), 100))
        for index, row in enumerate(rows[:100]):
            for column, key in enumerate(columns):
                value = row.get(key, "〈字段缺失〉") if isinstance(row, dict) else row[column]
                text = json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value
                self.table.setItem(index, column, QtWidgets.QTableWidgetItem(text[:2000]))
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.resizeColumnsToContents()
        for index in range(self.table.columnCount()):
            self.table.setColumnWidth(index, min(self.table.columnWidth(index) + 14, 320))
        self.table.horizontalHeader().setStretchLastSection(True)
        rows_height = self.table.rowCount() * self.table.verticalHeader().defaultSectionSize()
        self.table.setMinimumHeight(min(300, rows_height + self.table.horizontalHeader().sizeHint().height() + 12))
        self.raw.setPlainText(json.dumps({"raw_rows":data.get("raw_rows", []), "locations":data.get("locations", []),
                                         "complete":data.get("complete"), "sample_truncated":data.get("sample_truncated")}, ensure_ascii=False, indent=2)[:20000])
