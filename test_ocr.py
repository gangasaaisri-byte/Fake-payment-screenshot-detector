import pytesseract
import cv2

# Tesseract installation path
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

print("Tesseract Version:")
print(pytesseract.get_tesseract_version())

print("OCR Setup Successful!")