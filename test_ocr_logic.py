import cv2
import numpy as np
import os
import sys
import re
import easyocr

def clean_plate_text(text):
    text = re.sub(r'[^A-Z0-9]', '', text.upper())
    if len(text) < 7: return text
    # Map common OCR misreads (O,Z,S,G,B) to digits or letters depending on position
    to_digit = {'O': '0', 'D': '0', 'Q': '0', 'I': '1', 'L': '1', 'Z': '2', 'S': '5', 'G': '6', 'B': '8', 'T': '7'}
    to_letter = {'0': 'O', '1': 'I', '2': 'Z', '5': 'S', '8': 'B', '7': 'T'}
    res = list(text)
    for i in [0, 1]:
        if i < len(res) and res[i] in to_letter: res[i] = to_letter[res[i]]
    for i in [2, 3]:
        if i < len(res) and res[i] in to_digit: res[i] = to_digit[res[i]]
    for i in range(max(0, len(res)-4), len(res)):
        if res[i] in to_digit: res[i] = to_digit[res[i]]
    return "".join(res)

def test_ocr_logic():
    print("Testing OCR logic...")
    reader = easyocr.Reader(['en'], gpu=False)
    
    # Simulate a plate number
    plate_text = "TN47AH0504"
    img = np.ones((100, 400, 3), dtype=np.uint8) * 255
    cv2.putText(img, plate_text, (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.5, (0, 0, 0), 3)
    
    print(f"Running OCR on synthetic plate: {plate_text}")
    results = reader.readtext(img)
    
    found = False
    for (bbox, text, prob) in results:
        robust_clean = clean_plate_text(text)
        plate_pattern = r'^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$'
        print(f"Detected: '{text}' | Corrected: '{robust_clean}'")
        if re.match(plate_pattern, robust_clean):
            print(f"MATCH SUCCESS: {robust_clean}")
            found = True
            break
            
    # Test common misread
    misread = "TN4ZAH0SO4"
    corrected = clean_plate_text(misread)
    print(f"Misread test: '{misread}' -> '{corrected}' | Success: {bool(re.match(plate_pattern, corrected))}")

    if found:
        print("\nOVERALL TEST RESULT: PASSED")
    else:
        print("\nOVERALL TEST RESULT: FAILED")

if __name__ == '__main__':
    test_ocr_logic()
