from __future__ import annotations
import json
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from pathlib import Path
import shutil
import tempfile
import time
import unittest

try:
    from PySide6 import QtCore, QtTest, QtWidgets
except ModuleNotFoundError as error:
    if error.name != "PySide6":
        raise
    QT_AVAILABLE = False
else:
    QT_AVAILABLE = True
    from testbox.gui import MainWindow

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(QT_AVAILABLE, "PySide6 desktop dependency is not installed")
class GuiPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        shutil.copytree(ROOT / "plugins",self.root / "plugins",ignore=shutil.ignore_patterns("__pycache__"))
        self.window = MainWindow(self.root)
        self.addCleanup(self.close)
        self.window.show()
        self.app.processEvents()

    def close(self):
        self.assertTrue(QtCore.QThreadPool.globalInstance().waitForDone(30_000))
        self.app.processEvents()
        self.window.close()
        self.window.deleteLater()
        self.app.sendPostedEvents(None,QtCore.QEvent.Type.DeferredDelete)
        self.app.processEvents()

    def await_preview(self,panel):
        end = time.monotonic() + 15
        while panel.worker is not None and time.monotonic() < end:
            QtTest.QTest.qWait(10)
        self.assertIsNone(panel.worker,"preview timed out")
        self.assertIn("任务",panel.status.text())

    def test_adjust_preview_invalidate_then_reparse_real_host(self):
        p = self.root / "a.txt"
        p.write_text("id||value<EOR>001||A<EOR>002||B<EOR>",encoding="utf-8")
        self.window.navigate_to_command("data.preview", {"input":str(p),"options":{"format":"txt","delimiter":"||","record_separator":"<EOR>"}})
        panel = self.window.page_form.preview_panel
        source,editors,button = panel.editors[0]
        QtTest.QTest.mouseClick(button,QtCore.Qt.MouseButton.LeftButton)
        self.await_preview(panel)
        self.assertEqual(panel.table.rowCount(),2)
        self.assertEqual(panel.table.item(0,0).text(),"001")
        first = panel.last_task_id
        editors["delimiter"].setText("|")
        self.assertEqual(panel.table.rowCount(),0)
        self.assertIn("失效",panel.status.text())
        editors["delimiter"].setText("||")
        panel.preview(source,editors)
        self.await_preview(panel)
        self.assertNotEqual(panel.last_task_id,first)
        self.assertEqual(panel.table.item(1,1).text(),"B")
        self.assertEqual(self.window.page_form.form_widget.get_values()["options"]["delimiter"],"||")
        self.assertEqual(p.read_text(),"id||value<EOR>001||A<EOR>002||B<EOR>")

    def test_primary_preview_keeps_samples_in_workbench_and_links_to_history(self):
        path = self.root / "sample.csv"
        path.write_text("id\n001\n002\n", encoding="utf-8")
        self.window.navigate_to_command("data.preview", {"input": str(path), "sample_rows": 1})
        view = self.window.page_form
        panel = view.preview_panel
        self.assertFalse(panel.table.isVisible())
        self.assertTrue(view.form_widget.field_containers["inputs"].isHidden())
        QtTest.QTest.mouseClick(view.submit_btn, QtCore.Qt.MouseButton.LeftButton)
        self.await_preview(panel)
        self.assertEqual(self.window.stack.currentIndex(), 1)
        self.assertEqual(panel.table.rowCount(), 1)
        self.assertEqual(panel.table.item(0, 0).text(), "001")
        self.assertEqual(self.window.runtime.get_task_result(panel.last_task_id)["data"]["row_count"], 2)
        QtTest.QTest.mouseClick(panel.task_button, QtCore.Qt.MouseButton.LeftButton)
        self.assertEqual(self.window.page_result.current_task_id, panel.last_task_id)

    def test_source_switch_retains_drafts_but_submits_only_selected_mode(self):
        path = self.root / "sample.sql"
        sql = "CREATE TABLE sample (id INT);"
        path.write_text(sql, encoding="utf-8")
        self.window.navigate_to_command("sql.preview", {"input": str(path), "options": {"encoding": "utf-8"}})
        form = self.window.page_form.form_widget
        selector, _keys = form.source_groups[0]
        selector.setCurrentIndex(selector.findData("text"))
        form.fields["text"][1].setPlainText(sql)
        self.assertNotIn("input", form.get_values())
        self.assertNotIn("options", form.get_values())
        self.assertEqual(form.get_values()["text"], sql)
        selector.setCurrentIndex(selector.findData("input"))
        self.assertNotIn("text", form.get_values())
        self.assertEqual(form.get_values()["input"], str(path))
        self.assertEqual(form.get_values()["options"]["encoding"], "utf-8")

    def test_compare_and_sql_diff_preview_map_both_batch_sides_to_inputs(self):
        for command, suffix, content in (
            ("data.compare", ".csv", "id,value\n001,A\n"),
            ("sql.diff", ".sql", "CREATE TABLE sample (id INTEGER, value VARCHAR(10));"),
        ):
            paths = []
            for index in range(2):
                path = self.root / f"batch-{index}{suffix}"
                path.write_text(content, encoding="utf-8")
                paths.append(str(path))
            self.window.navigate_to_command(command, {"left_inputs": paths, "right_inputs": paths})
            panel = self.window.page_form.preview_panel
            for source, editors, _button in panel.editors:
                with self.subTest(command=command, side=source["input"]):
                    panel.preview(source, editors)
                    self.await_preview(panel)
                    result = self.window.runtime.get_task_result(panel.last_task_id)
                    self.assertEqual(result["status"], "success", result["message"])
                    self.assertEqual(len(panel.batch_items), 2)
                    self.assertTrue(all(item["status"] == "success" for item in panel.batch_items))
                    self.assertGreater(panel.table.rowCount(), 0)
                    panel.item_selector.setCurrentIndex(1)
                    self.assertGreater(panel.table.rowCount(), 0)

    def test_compare_batch_side_preview_preserves_all_sheet_selection(self):
        try:
            from openpyxl import Workbook
        except ModuleNotFoundError:
            self.skipTest("openpyxl is not installed")
        path = self.root / "sheets.xlsx"
        workbook = Workbook()
        workbook.active.title = "First"
        workbook.active.append(["id"])
        workbook.active.append(["001"])
        workbook.create_sheet("Second").append(["id"])
        workbook["Second"].append(["002"])
        workbook.save(path)
        workbook.close()
        self.window.navigate_to_command("data.compare", {
            "left_inputs": [str(path)], "right_inputs": [str(path)],
            "left_options": {"sheets": "all"}, "right_options": {"sheets": "all"},
        })
        panel = self.window.page_form.preview_panel
        for source, editors, _button in panel.editors:
            panel.preview(source, editors)
            self.await_preview(panel)
            self.assertEqual([item["input"]["sheet"] for item in panel.batch_items], ["First", "Second"])
            self.assertEqual(panel.table.item(0, 0).text(), "001")
            panel.item_selector.setCurrentIndex(1)
            self.assertEqual(panel.table.item(0, 0).text(), "002")

    def test_advanced_options_editor_and_preview_stay_synchronized(self):
        p=self.root / "a.csv"
        p.write_text("id;value\n001;A\n",encoding="utf-8")
        self.window.navigate_to_command("data.preview",{"input":str(p)})
        panel=self.window.page_form.preview_panel
        _kind,widget = self.window.page_form.form_widget.fields["options"]
        widget.setText(json.dumps({"delimiter":";","max_rows":7}))
        source,editors,button=panel.editors[0]
        self.assertEqual(editors["delimiter"].text(),";")
        panel.preview(source,editors)
        self.await_preview(panel)
        self.assertEqual(panel.table.columnCount(),2)
        self.assertEqual(self.window.page_form.form_widget.get_values()["options"]["max_rows"],7)

    def test_preview_parse_failure_does_not_show_old_success(self):
        p=self.root / "a.csv"
        p.write_text("id,id\n1,2\n",encoding="utf-8")
        self.window.navigate_to_command("data.preview",{"input":str(p)})
        panel=self.window.page_form.preview_panel
        source,editors,_button=panel.editors[0]
        panel.preview(source,editors)
        self.await_preview(panel)
        self.assertIn("失败",panel.status.text())
        self.assertEqual(panel.table.rowCount(),0)
        self.assertEqual(self.window.runtime.get_task(panel.last_task_id)["status"],"FAILED")

    def test_input_change_during_preview_discards_outdated_response(self):
        p=self.root / "a.csv"
        p.write_text("id\n001\n",encoding="utf-8")
        self.window.navigate_to_command("data.preview",{"input":str(p)})
        panel=self.window.page_form.preview_panel
        source,editors,_button=panel.editors[0]
        panel.preview(source,editors)
        editors["delimiter"].setText(";")
        self.await_preview(panel)
        self.assertIn("失效",panel.status.text())
        self.assertEqual(panel.table.rowCount(),0)

    def test_sql_text_editor_round_trip_preserves_newlines(self):
        self.assertIn("sql.diff", self.window.runtime.list_commands())
        text="CREATE TABLE t (\n id INTEGER,\n name VARCHAR(10)\n);"
        self.window.navigate_to_command("sql.diff",{"left_text":text,"right_text":text})
        form=self.window.page_form.form_widget
        self.assertEqual(form.get_values()["left_text"],text)
        self.assertEqual(form.fields["left_text"][0],"multiline")
        panel=self.window.page_form.preview_panel
        source,editors,_button=panel.editors[0]
        panel.preview(source,editors)
        self.await_preview(panel)
        self.assertGreater(panel.table.rowCount(),0)
        self.assertNotIn("失败",panel.status.text())
        mode = form.fields["left_mode"][1]
        mode.setCurrentIndex(mode.findData("structure"))
        self.assertIn("失效",panel.status.text())
        self.assertEqual(panel.table.rowCount(),0)

    def test_compare_preview_and_submit_use_same_separator_through_host(self):
        left=self.root / "expected.txt"
        right=self.root / "actual.json"
        left.write_text("id||value<EOR>001||A<EOR>",encoding="utf-8")
        right.write_text('[{"id":"001","value":"A"}]',encoding="utf-8")
        self.window.navigate_to_command("data.compare",{"left":str(left),"right":str(right)})
        view=self.window.page_form
        panel=view.preview_panel
        source,editors,_button=panel.editors[0]
        editors["format"].setCurrentText("txt")
        editors["delimiter"].setText("||")
        editors["record_separator"].setText("<EOR>")
        panel.preview(source,editors)
        self.await_preview(panel)
        self.assertEqual(panel.table.item(0,0).text(),"001")
        view._on_submit()
        end=time.monotonic()+15
        while self.window.stack.currentIndex()==2 and time.monotonic()<end:
            QtTest.QTest.qWait(10)
        self.assertEqual(self.window.stack.currentIndex(),3)
        task=self.window.page_result.current_task_id
        result=self.window.runtime.get_task_result(task)
        self.assertEqual(result["status"],"success")
        self.assertTrue(result["data"]["equal"])
        self.assertEqual(self.window.runtime.get_task(task)["params"]["left_options"]["delimiter"],"||")

    def test_batch_preview_switches_items_and_partial_failure_is_visible(self):
        bad=self.root/'bad.csv';bad.write_text('id,id\n1,2\n')
        good=self.root/'good.csv';good.write_text('id,v\n001,A\n')
        self.window.navigate_to_command('data.preview', {'inputs':[str(bad),str(good)]})
        panel=self.window.page_form.preview_panel
        source,editors,_button=panel.editors[0]
        panel.preview(source,editors);self.await_preview(panel)
        self.assertEqual(panel.item_selector.count(),2)
        self.assertIn('失败',panel.status.text())
        self.assertEqual(panel.table.rowCount(),0)
        panel.item_selector.setCurrentIndex(1);self.app.processEvents()
        self.assertEqual(panel.table.item(0,0).text(),'001')
        picker=self.window.page_form.form_widget.fields['inputs'][1]
        picker.set_paths([str(good)]);self.app.processEvents()
        self.assertEqual(panel.table.rowCount(),0)
        self.assertIn('失效',panel.status.text())
        panel.preview(source,editors);self.await_preview(panel)
        self.assertEqual(panel.item_selector.count(),1)
        self.assertEqual(panel.table.item(0,0).text(),'001')

    def test_fixed_width_editor_round_trip_and_real_host(self):
        path=self.root/'fixed.txt';path.write_text('001张三\n002李四\n')
        options={'format':'fixed','widths':[3,2],'width_unit':'characters','has_header':False,'columns':['id','name']}
        self.window.navigate_to_command('data.preview',{'input':str(path),'options':options})
        panel=self.window.page_form.preview_panel
        source,editors,_button=panel.editors[0]
        self.assertEqual(json.loads(editors['widths'].text()),[3,2])
        panel.preview(source,editors);self.await_preview(panel)
        self.assertEqual(panel.table.item(0,1).text(),'张三')
        self.assertEqual(self.window.page_form.form_widget.get_values()['options']['widths'],[3,2])
        editors['widths'].setText('[3,1]')
        panel.preview(source,editors);self.await_preview(panel)
        self.assertIn('失败',panel.status.text());self.assertEqual(panel.table.rowCount(),0)

    def test_excel_batch_sheet_preview_can_switch(self):
        try:
            import openpyxl
        except ModuleNotFoundError:
            self.skipTest("openpyxl not installed")
        path=self.root/'book.xlsx';book=openpyxl.Workbook();book.active.title='客户'
        book.active.append(['id']);book.active.append(['001'])
        sheet=book.create_sheet('订单');sheet.append(['order']);sheet.append(['A'])
        book.save(path);book.close()
        self.window.navigate_to_command('data.preview',{'input':str(path),'options':{'sheets':'all'}})
        panel=self.window.page_form.preview_panel
        source,editors,_button=panel.editors[0]
        panel.preview(source,editors);self.await_preview(panel)
        self.assertEqual(panel.item_selector.count(),2)
        self.assertEqual(panel.table.item(0,0).text(),'001')
        panel.item_selector.setCurrentIndex(1);self.app.processEvents()
        self.assertEqual(panel.table.item(0,0).text(),'A')

    def test_directory_picker_is_nonrecursive_sorted_and_invalidates(self):
        from unittest.mock import patch
        directory=self.root/'inputs';directory.mkdir()
        (directory/'b.csv').write_text('id\n2\n')
        (directory/'a.json').write_text('[{"id":"1"}]')
        (directory/'ignore.xml').write_text('<a/>')
        sub=directory/'sub';sub.mkdir();(sub/'c.csv').write_text('id\n3\n')
        try:
            (directory/'link.csv').symlink_to(directory/'b.csv')
        except OSError:
            pass
        self.window.navigate_to_command('data.preview')
        picker=self.window.page_form.form_widget.fields['inputs'][1]
        from testbox.gui_files import FileDialog
        with patch.object(FileDialog,'getExistingDirectory',return_value=str(directory)):
            picker._add_directory()
        self.assertEqual([Path(p).name for p in picker.get_paths()],['a.json','b.csv'])
        self.assertEqual("尚未预览", self.window.page_form.preview_panel.status.text())

    def test_navigation_and_reset_do_not_accumulate_preview_panels(self):
        from testbox.gui_preview import ParsingPreviewPanel

        view = self.window.page_form
        for command in ("data.preview", "data.compare", "sql.diff", "data.check", "sql.preview",
                        "sql.codecheck", "data.preview", "data.preview"):
            with self.subTest(command=command):
                self.window.navigate_to_command(command)
                panels = [view.form_container_layout.itemAt(index).widget()
                          for index in range(view.form_container_layout.count())
                          if isinstance(view.form_container_layout.itemAt(index).widget(), ParsingPreviewPanel)]
                expected = 1 if "x-preview" in view.current_schema else 0
                self.assertEqual(len(panels), expected)
                self.assertEqual(view.form_container_layout.count(), 1 + expected)
                self.app.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
                self.app.processEvents()
                self.assertEqual(len(view.findChildren(ParsingPreviewPanel)), expected)
        view._reset_form()
        self.app.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
        self.app.processEvents()
        self.assertEqual(len(view.findChildren(ParsingPreviewPanel)), 1)

    def test_schema_failure_removes_previous_preview(self):
        from unittest.mock import patch
        from testbox.gui_preview import ParsingPreviewPanel

        self.window.navigate_to_command("data.preview")
        view = self.window.page_form
        with patch.object(self.window.runtime, "get_command_schema", side_effect=ValueError("fixture failure")):
            view.load_command("data.compare")
        self.app.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
        self.app.processEvents()
        self.assertIsNone(view.preview_panel)
        self.assertEqual(view.form_container_layout.count(), 0)
        self.assertEqual(view.findChildren(ParsingPreviewPanel), [])

    def test_switching_during_real_host_preview_keeps_only_current_panel(self):
        from testbox.gui_preview import ParsingPreviewPanel

        path = self.root / "switch.csv"
        path.write_text("id\n001\n", encoding="utf-8")
        self.window.navigate_to_command("data.preview", {"input": str(path)})
        old = self.window.page_form.preview_panel
        source, editors, _button = old.editors[0]
        old.preview(source, editors)
        self.assertIsNotNone(old.worker)
        self.window.navigate_to_command("data.compare")
        current = self.window.page_form.preview_panel
        self.assertTrue(old._disposed)
        self.assertTrue(old.isHidden())
        self.assertTrue(QtCore.QThreadPool.globalInstance().waitForDone(30_000))
        self.app.processEvents()
        self.app.sendPostedEvents(None, QtCore.QEvent.Type.DeferredDelete)
        self.app.processEvents()
        self.assertEqual(self.window.page_form.findChildren(ParsingPreviewPanel), [current])
        self.assertEqual(current.status.text(), "尚未预览")
        self.assertTrue(all(button.isEnabled() for _source, _editors, button in current.editors))
        tasks = self.window.runtime.list_tasks(command="data.preview")
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["status"], "SUCCEEDED")


if __name__ == "__main__":
    unittest.main()
