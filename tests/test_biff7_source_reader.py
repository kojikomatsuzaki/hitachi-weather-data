import unittest
from unittest.mock import patch
from types import SimpleNamespace
import xlrd
from xlrd.sheet import Sheet
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from biff7_source_reader import decode_exact_cp932_payload, read_verified_bytes

class TestBoundedStringAdapter(unittest.TestCase):
    def test_two_reproduced_cases(self):
        for value in ("（昭和28年）", "1992年"):
            payload=value.encode("cp932")
            data=len(payload).to_bytes(2,"little")+payload
            self.assertEqual(decode_exact_cp932_payload(70,"cp932",data),value)
    def test_unrecognized_version_encoding_or_length(self):
        payload="1992年".encode("cp932")
        data=len(payload).to_bytes(2,"little")+payload
        for version,encoding,contents in [(80,"cp932",data),(50,"cp932",data),(70,"cp1252",data),
                                            (70,"cp932",data[:-1]),(70,"cp932",data+b"\x00")]:
            self.assertIsNone(decode_exact_cp932_payload(version,encoding,contents))
    def test_ascii_uses_stock(self):
        self.assertIsNone(decode_exact_cp932_payload(70,"cp932",b'\x03\x00abc'))
    def test_invalid_cp932_fails_closed(self):
        with self.assertRaises(UnicodeDecodeError):
            decode_exact_cp932_payload(70,"cp932",b'\x01\x00\x81')

    def test_stock_reader_is_untouched(self):
        book = object()
        with patch("biff7_source_reader.xlrd.open_workbook", return_value=book) as reader:
            actual, evidence = read_verified_bytes(b"source")
        self.assertIs(actual, book)
        self.assertEqual(evidence["reader"], "stock_xlrd")
        reader.assert_called_once_with(file_contents=b"source", formatting_info=True)

    def test_unknown_error_does_not_retry(self):
        with patch("biff7_source_reader.xlrd.open_workbook", side_effect=xlrd.XLRDError("unknown error")) as reader:
            with self.assertRaises(xlrd.XLRDError):
                read_verified_bytes(b"source")
        self.assertEqual(reader.call_count, 1)

    def test_unrecognized_version_does_not_adapt(self):
        failure = xlrd.XLRDError("Expected CONTINUE record; found record-type 0x00BE")
        with patch("biff7_source_reader.xlrd.open_workbook", side_effect=[failure, SimpleNamespace(biff_version=80, encoding="cp932")]) as reader:
            with self.assertRaises(ValueError):
                read_verified_bytes(b"source")
        self.assertEqual(reader.call_count, 2)

    def test_scoped_adapter_restores_reader_after_failure(self):
        original = Sheet.string_record_contents
        failure = xlrd.XLRDError("Expected CONTINUE record; found record-type 0x00BE")
        with patch("biff7_source_reader.xlrd.open_workbook",
                   side_effect=[failure, SimpleNamespace(biff_version=70, encoding="cp932"), RuntimeError("reader failed")]):
            with self.assertRaises(RuntimeError):
                read_verified_bytes(b"source")
        self.assertIs(Sheet.string_record_contents, original)

if __name__=="__main__":
    unittest.main()
