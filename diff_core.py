import io
import re
import string
import pdfplumber

# ---------------- Text cleaning ----------------

UNWANTED_PATTERNS = [
    r"\(cid:\d+\)",   # remove (cid:102) etc.
    r"\u2022",        # bullet characters
    r"[•]"          # other bullet-like symbols
]

def clean_line(text: str) -> str:
    """
    Clean a single 'line' of text:
    - remove PDF artifacts and bullets
    - try to restore missing spaces (CamelCase, letters+digits)
    - remove unwanted punctuation
    - normalize whitespace
    """
    if not text:
        return ""

    for pat in UNWANTED_PATTERNS:
        text = re.sub(pat, " ", text)

    # remove vertical bars used as fake columns
    text = re.sub(r"[|]+", " ", text)

    # keep only printable characters
    text = "".join(ch for ch in text if ch.isprintable())

    # restore spaces between camelCase and letters/digits
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    text = re.sub(r"(?<=[A-Za-z])(?=\d)", " ", text)
    text = re.sub(r"(?<=\d)(?=[A-Za-z])", " ", text)

    # drop most punctuation except these
    drop = set(string.punctuation) - set(".,:-")
    text = "".join(ch for ch in text if ch not in drop)

    # normalize spaces
    text = re.sub(r"\s+", " ", text).strip()

    return text


# ---------------- PDF diff core ----------------

class PDFTableDiffChecker:
    """
    Compare two PDFs as page-wise lists of lines.

    For each page:
      - only_in_pdf1: lines only in PDF 1  (with original line_number)
      - only_in_pdf2: lines only in PDF 2  (with original line_number)
      - different_lines: same index in both PDFs but different text
    """

    def __init__(self, pdf1_source, pdf2_source, from_bytes: bool = False):
        """
        pdf1_source, pdf2_source:
          - if from_bytes=False: file paths (str or Path)
          - if from_bytes=True: raw bytes (e.g. FastAPI UploadFile.read())
        """
        self.pdf1_source = pdf1_source
        self.pdf2_source = pdf2_source
        self.from_bytes = from_bytes

        self.pages_pdf1 = {}        # page -> [cleaned lines]
        self.pages_pdf2 = {}        # page -> [cleaned lines]

        # page -> [ { "line_number": int, "text": str } ]
        self.only_in_pdf1 = {}
        self.only_in_pdf2 = {}

        # page -> [ { "line_number": int, "pdf1_text": str, "pdf2_text": str } ]
        self.different_lines = {}

    # ----- internal helpers -----

    def _open_pdf(self, source):
        """
        Open PDF either from bytes (BytesIO) or from a file path.
        """
        if self.from_bytes:
            return pdfplumber.open(io.BytesIO(source))
        return pdfplumber.open(str(source))

    def _extract_pages_as_lines(self, pdf_source) -> dict:
        """
        pdf_source can be:
          - a file path (str / Path)
          - raw bytes (if self.from_bytes=True)
          - a file-like object (io.BytesIO) if you call _open_pdf yourself
        """
        pages = {}
        # if caller passed bytes or path directly, use _open_pdf
        with self._open_pdf(pdf_source) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                if not text:
                    pages[i] = []
                    continue

                lines = []
                for raw_line in text.splitlines():
                    cleaned = clean_line(raw_line)
                    if cleaned:
                        lines.append(cleaned)
                pages[i] = lines
        return pages

    def _compute_line_differences(self):
        """
        Build lists of lines that appear only in one PDF.
        Each item keeps the original line index (1-based) on that page.
        """
        all_pages = set(self.pages_pdf1.keys()) | set(self.pages_pdf2.keys())
        for p in sorted(all_pages):
            lines1 = self.pages_pdf1.get(p, [])
            lines2 = self.pages_pdf2.get(p, [])

            set2 = set(lines2)
            set1 = set(lines1)

            self.only_in_pdf1[p] = [
                {"line_number": idx + 1, "text": line}
                for idx, line in enumerate(lines1)
                if line not in set2
            ]
            self.only_in_pdf2[p] = [
                {"line_number": idx + 1, "text": line}
                for idx, line in enumerate(lines2)
                if line not in set1
            ]

    def _compute_positional_differences(self):
        """
        Lines that exist at the same page & index in both PDFs,
        but the text is different.
        """
        all_pages = set(self.pages_pdf1.keys()) | set(self.pages_pdf2.keys())
        for p in sorted(all_pages):
            lines1 = self.pages_pdf1.get(p, [])
            lines2 = self.pages_pdf2.get(p, [])
            max_len = max(len(lines1), len(lines2)) if (lines1 or lines2) else 0

            diffs = []
            for idx in range(max_len):
                line1 = lines1[idx] if idx < len(lines1) else None
                line2 = lines2[idx] if idx < len(lines2) else None
                if line1 is not None and line2 is not None and line1 != line2:
                    diffs.append(
                        {
                            "line_number": idx + 1,
                            "pdf1_text": line1,
                            "pdf2_text": line2,
                        }
                    )
            self.different_lines[p] = diffs

    # ----- public API -----

    def run(self):
        self.pages_pdf1 = self._extract_pages_as_lines(self.pdf1_source)
        self.pages_pdf2 = self._extract_pages_as_lines(self.pdf2_source)
        self._compute_line_differences()
        self._compute_positional_differences()

    def to_dict(self):
        """
        Helper for FastAPI / JSON usage.
        """
        return {
            "only_in_pdf1": self.only_in_pdf1,
            "only_in_pdf2": self.only_in_pdf2,
            "different_lines": self.different_lines,
        }

    def print_report(self):
        print("=" * 80)
        print("Lines present in PDF 1 but not in PDF 2 (page-wise)")
        print("=" * 80)
        for p in sorted(self.only_in_pdf1.keys()):
            print(f"\n--- Page {p} ---")
            lines = self.only_in_pdf1[p]
            if lines:
                for item in lines:
                    print(f"line {item['line_number']}: {item['text']}")
            else:
                print("None")

        print("\n" + "=" * 80)
        print("Lines present in PDF 2 but not in PDF 1 (page-wise)")
        print("=" * 80)
        for p in sorted(self.only_in_pdf2.keys()):
            print(f"\n--- Page {p} ---")
            lines = self.only_in_pdf2[p]
            if lines:
                for item in lines:
                    print(f"line {item['line_number']}: {item['text']}")
            else:
                print("None")

        print("\n" + "=" * 80)
        print("Lines that exist in both PDFs but contain different text (same page & index)")
        print("=" * 80)
        for p in sorted(self.different_lines.keys()):
            diffs = self.different_lines[p]
            print(f"\n--- Page {p} ---")
            if diffs:
                for diff in diffs:
                    rn = diff["line_number"]
                    print(f"line {rn}:")
                    print(f"  PDF 1: {diff['pdf1_text']}")
                    print(f"  PDF 2: {diff['pdf2_text']}")
                    print("-" * 40)
            else:
                print("None")


if __name__ == "__main__":
    pdf1 = "file1.pdf"
    pdf2 = "file2.pdf"
    checker = PDFTableDiffChecker(pdf1, pdf2, from_bytes=False)
    checker.run()
    checker.print_report()
