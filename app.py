import os
import tempfile
from flask import Flask, request, Response
from flask_cors import CORS
import fitz  # PyMuPDF
from pdf2image import convert_from_path
import pytesseract

app = Flask(__name__)
CORS(app)

def extract_page_text(doc, page_num, pdf_path):
    """Try direct text extraction first; fall back to OCR if empty."""
    text = doc[page_num].get_text().strip()
    if text:
        return text
    # OCR fallback for scanned pages
    images = convert_from_path(pdf_path, dpi=200, first_page=page_num + 1, last_page=page_num + 1)
    return pytesseract.image_to_string(images[0]).strip()

@app.route("/ocr", methods=["POST"])
def ocr_pdf():
    if "file" not in request.files:
        return {"error": "No file uploaded. Send a PDF as 'file' in multipart/form-data."}, 400

    pdf = request.files["file"]
    if not pdf.filename.lower().endswith(".pdf"):
        return {"error": "Only PDF files are accepted."}, 400

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "input.pdf")
        pdf.save(pdf_path)

        doc = fitz.open(pdf_path)
        parts = []
        for i in range(len(doc)):
            text = extract_page_text(doc, i, pdf_path)
            parts.append(f"Page {i + 1} start\n\n{text}\n\nPage {i + 1} end")
        doc.close()

        result = "\n\n".join(parts)

    return Response(result, mimetype="text/plain")

@app.route("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
