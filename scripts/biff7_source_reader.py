"""Narrow read-only adapter for legacy CP932 formula-result byte strings.

Stock xlrd is always attempted first. Only the observed CONTINUE failure,
BIFF7, and an exact CP932 payload-length match permit the fallback.
"""
from contextlib import contextmanager
import struct
from threading import RLock
import xlrd
from xlrd.sheet import Sheet

_READER_LOCK = RLock()
_EXPECTED_ERRORS = {
    "Expected CONTINUE record; found record-type 0x00BE",
    "Expected CONTINUE record; found record-type 0x0201",
}

def decode_exact_cp932_payload(version, encoding, data):
    """Return None when the narrow legacy workaround does not apply."""
    if version != 70 or encoding != "cp932" or len(data) < 2:
        return None
    declared = struct.unpack_from("<H", data)[0]
    payload = data[2:]
    if len(payload) != declared:
        return None
    result = payload.decode("cp932", errors="strict")
    return result if len(result) != declared else None

@contextmanager
def _scoped_reader(adaptations):
    stock_reader = Sheet.string_record_contents
    def read(sheet, data):
        result = decode_exact_cp932_payload(sheet.biff_version, sheet.book.encoding, data)
        if result is None:
            return stock_reader(sheet, data)
        adaptations.append({"sheet":sheet.name, "declared_bytes":len(data)-2,
                            "decoded_characters":len(result), "raw_hex":data.hex(),
                            "decoded":result})
        return result
    Sheet.string_record_contents = read
    try:
        yield
    finally:
        Sheet.string_record_contents = stock_reader

def read_verified_bytes(content):
    """Return book and reader evidence; caller checks source hashes first.

    Full sheet loading occurs in the lock/scope. Do not use with other
    concurrent, uncoordinated calls into xlrd in the same process.
    """
    with _READER_LOCK:
        try:
            book = xlrd.open_workbook(file_contents=content, formatting_info=True)
            return book, {"reader":"stock_xlrd", "adaptations":[]}
        except xlrd.XLRDError as error:
            if str(error) not in _EXPECTED_ERRORS:
                raise
            original_error = str(error)
        globals_book = xlrd.open_workbook(file_contents=content, formatting_info=True, on_demand=True)
        if (globals_book.biff_version, globals_book.encoding) != (70, "cp932"):
            raise ValueError(f"Fallback refused: {globals_book.biff_version}, {globals_book.encoding}")
        adaptations = []
        with _scoped_reader(adaptations):
            book = xlrd.open_workbook(file_contents=content, formatting_info=True)
        if not adaptations:
            raise ValueError("Fallback did not exercise the verified adaptation")
        return book, {"reader":"biff7_cp932_exact_payload", "stock_error":original_error,
                      "adaptations":adaptations}
