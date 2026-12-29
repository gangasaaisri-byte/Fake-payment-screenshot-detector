from flask import Flask, render_template, request
import os
import hashlib
import sqlite3
import pytesseract
import re
from PIL import Image, ImageOps
from werkzeug.utils import secure_filename
from uuid import uuid4

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def create_database():
    conn = sqlite3.connect("payments.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS screenshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            image_hash TEXT UNIQUE
        )
    """)
    conn.commit()
    conn.close()

create_database()


def extract_details(text):
    details = {
        "amount": "Not found",
        "transaction_id": "Not found",
        "upi_id": "Not found",
        "date_time": "Not found",
        "payment_status": "Unclear"
    }

    # Amount
    amount = re.search(
        r'(?:₹|Rs\.?|INR)\s*([0-9,]+(?:\.\d{1,2})?)',
        text,
        re.IGNORECASE
    )

    if amount:
        details["amount"] = "₹" + amount.group(1)

    # UPI ID
    upi = re.search(
        r'[\w.\-]+@[\w]+',
        text
    )

    if upi:
        details["upi_id"] = upi.group(0)

    # Transaction ID / UTR / Reference
    txn = re.search(
        r'(?:transaction\s*id|txn\s*id|utr|reference\s*(?:no|number)?|'
        r'transaction\s*no)\s*[:#\-]?\s*([A-Za-z0-9\-]{6,})',
        text,
        re.IGNORECASE
    )

    if txn:
        details["transaction_id"] = txn.group(1)

    # Date
    date = re.search(
        r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}'
        r'(?:\s+\d{1,2}:\d{2}(?:\s*[AP]M)?)?',
        text,
        re.IGNORECASE
    )

    if date:
        details["date_time"] = date.group(0)

    # Payment status text
    lower_text = text.lower()

    if any(word in lower_text for word in [
        "payment successful", "paid successfully",
        "payment completed", "transaction successful"
    ]):
        details["payment_status"] = "Success text detected"

    elif any(word in lower_text for word in [
        "failed", "payment declined", "transaction failed"
    ]):
        details["payment_status"] = "Failure text detected"

    elif "pending" in lower_text:
        details["payment_status"] = "Pending text detected"

    return details


@app.route("/", methods=["GET", "POST"])
def home():
    result = None

    if request.method == "POST":
        file = request.files.get("screenshot")

        if not file or file.filename == "":
            result = {"error": "Please choose an image."}

        elif not file.filename.lower().endswith(
            (".jpg", ".jpeg", ".png")
        ):
            result = {"error": "Please upload JPG or PNG."}

        else:
            filename = secure_filename(file.filename)
            unique_name = str(uuid4()) + "_" + filename
            filepath = os.path.join(UPLOAD_FOLDER, unique_name)
            file.save(filepath)

            conn = sqlite3.connect("payments.db")
            cursor = conn.cursor()

            try:
                with Image.open(filepath) as img:
                    img.verify()

                with Image.open(filepath) as img:
                    image_format = img.format
                    width, height = img.size
                    processed = ImageOps.grayscale(img)
                    extracted_text = pytesseract.image_to_string(
                        processed
                    )

                with open(filepath, "rb") as f:
                    image_hash = hashlib.sha256(
                        f.read()
                    ).hexdigest()

                cursor.execute(
                    "SELECT id FROM screenshots WHERE image_hash = ?",
                    (image_hash,)
                )

                if cursor.fetchone():
                    result = {
                        "duplicate": True,
                        "message": "Suspicious: Duplicate image detected."
                    }

                else:
                    cursor.execute(
                        "INSERT INTO screenshots (image_hash) VALUES (?)",
                        (image_hash,)
                    )
                    conn.commit()

                    details = extract_details(extracted_text)

                    result = {
                        "duplicate": False,
                        "message": "Image analysis completed.",
                        "format": image_format,
                        "dimensions": f"{width} x {height}",
                        "details": details,
                        "extracted_text": extracted_text
                    }

            except Exception as e:
                result = {
                    "error": (
                        "Image/OCR processing failed: " + str(e)[:200]
                    )
                }

            finally:
                conn.close()

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run(debug=True)