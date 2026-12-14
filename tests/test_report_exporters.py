import csv
import io
import unittest

from apps.reports.exporters import csv_bytes, report_to_rows, xlsx_bytes


class ReportExporterTests(unittest.TestCase):
    def test_list_of_rows_is_preserved(self):
        rows = [{"Ведомство": "МВД", "Количество": 3}]
        self.assertEqual(report_to_rows({"rows": rows}), rows)

    def test_aggregate_dict_becomes_key_value_table(self):
        self.assertEqual(report_to_rows({"total": 10}), [{"Показатель": "total", "Значение": 10}])

    def test_nested_dict_is_flattened(self):
        rows = report_to_rows({"counts": {"SENT": 2, "CLOSED": 1}})
        self.assertEqual(rows[0]["Показатель"], "counts.SENT")
        self.assertEqual(rows[0]["Значение"], 2)

    def test_csv_is_utf8_with_bom_and_semicolon_delimiter(self):
        content = csv_bytes({"rows": [{"Ведомство": "МВД", "Количество": 3}]})
        self.assertTrue(content.startswith(b"\xef\xbb\xbf"))
        decoded = content.decode("utf-8-sig")
        parsed = list(csv.DictReader(io.StringIO(decoded), delimiter=";"))
        self.assertEqual(parsed[0]["Ведомство"], "МВД")
        self.assertEqual(parsed[0]["Количество"], "3")

    def test_xlsx_is_valid_workbook(self):
        from openpyxl import load_workbook
        content = xlsx_bytes({"rows": [{"Department": "MVD", "Count": 5}]})
        workbook = load_workbook(io.BytesIO(content), read_only=True)
        sheet = workbook["Отчет"]
        self.assertEqual(list(sheet.values)[0], ("Department", "Count"))
        self.assertEqual(list(sheet.values)[1], ("MVD", 5))

    def test_empty_report_has_header(self):
        content = csv_bytes({})
        self.assertIn("Показатель;Значение", content.decode("utf-8-sig"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
