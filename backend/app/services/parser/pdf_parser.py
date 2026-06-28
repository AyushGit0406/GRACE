import pdfplumber
import re

def parse_pdf(file_path: str) -> str:
    texts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            # Skip tiny pages (likely artifacts)
            if page.height < 6:
                continue
            text = page.extract_text()
            if not text:
                continue
            lines = []
            for line in text.split("\n"):
                line = line.strip()
                # Skip page numbers
                if re.match(r"^\d+$", line):
                    continue
                # Skip QR/barcode patterns
                if re.match(r"^[A-Z0-9]{10,}$", line):
                    continue
                # Skip symbol-heavy lines
                if len(line) > 0:
                    alpha_ratio = sum(c.isalpha() for c in line) / len(line)
                    if alpha_ratio < 0.3:
                        continue
                # Skip very short lines
                if len(line) < 20:
                    continue
                lines.append(line)
            texts.append(" ".join(lines))

    # Final clean
    full_text = "\n".join(texts)
    full_text = re.sub(r"[ \t]+", " ", full_text)
    full_text = re.sub(r"\n{3,}", "\n\n", full_text)
    return full_text.strip()