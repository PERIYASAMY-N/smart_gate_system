import os
import sys

# Ensure local modules are found
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import init_db  # type: ignore
from app import app  # type: ignore

def main():
    print("--- COLLEGE BUS MONITORING SYSTEM ---")
    print("Initializing Database...")
    init_db()
    
    print("Starting AI Camera System and Dashboard...")
    print("Camera starts...")
    print("YOLO model loads...")
    print("OCR initializes...")
    
    # Run Flask App
    app.run(debug=True, threaded=True, port=5000, host='0.0.0.0')

if __name__ == '__main__':
    main()
