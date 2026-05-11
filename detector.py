import cv2  # type: ignore
import easyocr  # type: ignore
import sqlite3
from ultralytics import YOLO  # type: ignore
import numpy as np  # type: ignore
import os
import re
from datetime import datetime
from database import get_db_connection  # type: ignore

# Resolve PyTorch safe loading warning for newer versions
try:
    import torch  # type: ignore
    # Allow ultralytics classes to be loaded safely
    if hasattr(torch.serialization, 'add_safe_globals'):
        import ultralytics  # type: ignore
        torch.serialization.add_safe_globals([ultralytics.nn.tasks.DetectionModel])
except Exception:
    pass

class BusDetector:
    reader: 'easyocr.Reader'
    model: 'YOLO'
    
    def __init__(self, model_path='models/best.pt'):
        # Ensure model directory exists
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        
        self.reader: 'easyocr.Reader' = None # type: ignore
        self.model: 'YOLO' = None # type: ignore
        self.model_loaded = False
        
        # Initialize YOLO
        try:
            if not os.path.exists(model_path):
                print(f"Model {model_path} not found. Attempting fallback to yolov8n.pt...")
                self.model = YOLO('yolov8n.pt')
            else:
                self.model = YOLO(model_path)
            self.model_loaded = True
        except Exception as e:
            print(f"Failed to load YOLO model: {e}")
            
        # Initialize EasyOCR
        try:
            self.reader = easyocr.Reader(['en'], gpu=False)
        except Exception as e:
            print(f"Failed to initialize EasyOCR: {e}")
            
        # Cooldown mechanism for plate detection
        self.last_detection = {}
        
    def clean_plate_text(self, text):
        # Clean text: uppercase and alphanumeric only
        text = re.sub(r'[^A-Z0-9]', '', text.upper())
        if len(text) < 7: return text
        
        # Mappings for common OCR errors
        to_digit = {'O': '0', 'D': '0', 'Q': '0', 'I': '1', 'L': '1', 'Z': '2', 'S': '5', 'G': '6', 'B': '8', 'T': '7'}
        to_letter = {'0': 'O', '1': 'I', '2': 'Z', '5': 'S', '8': 'B', '7': 'T'}
        
        res = list(text)
        # Positions 0,1: Letters (State code)
        for i in [0, 1]:
            if i < len(res) and res[i] in to_letter: res[i] = to_letter[res[i]]
        # Positions 2,3: Digits (District code)
        for i in [2, 3]:
            if i < len(res) and res[i] in to_digit: res[i] = to_digit[res[i]]
        # Last 4 positions: Digits
        for i in range(max(0, len(res)-4), len(res)):
            if res[i] in to_digit: res[i] = to_digit[res[i]]
            
        return "".join(res)

    def process_frame(self, frame: np.ndarray):  # type: ignore
        if not self.model_loaded or self.model is None or frame is None:
            return frame, None
            
        vehicle_classes = [2, 3, 5, 7]
        results = self.model(frame, stream=True, verbose=False)
        detected_plate = None
        
        for r in results:  # type: ignore
            boxes = r.boxes  # type: ignore
            for box in boxes:  # type: ignore
                cls = int(box.cls[0])  # type: ignore
                if cls not in vehicle_classes and not os.path.exists('models/best.pt'):
                    continue
                
                x1, y1, x2, y2 = box.xyxy[0]  # type: ignore
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 1)
                
                roi_y1 = y1 + int((y2 - y1) * 0.5)
                plate_roi = frame[roi_y1:y2, x1:x2] # type: ignore
                
                if plate_roi.size > 0 and self.reader is not None: # type: ignore
                    gray = cv2.cvtColor(plate_roi, cv2.COLOR_BGR2GRAY)
                    gray = cv2.bilateralFilter(gray, 11, 17, 17)
                    
                    ocr_results = self.reader.readtext(gray) # type: ignore
                    for (bbox, text, prob) in ocr_results:
                        clean_text = self.clean_plate_text(text)
                        
                        # Regex for Indian Plate (Example: TN47AH0504)
                        plate_pattern = r'^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$'
                        
                        if re.match(plate_pattern, clean_text) and prob > 0.15:
                            detected_plate = clean_text
                            cv2.putText(frame, f"PLATE: {detected_plate}", (x1, y1 - 10), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
                            break
                
                if detected_plate: break
            if detected_plate: break
                            
        if detected_plate:
            self.process_detected_plate(detected_plate) # type: ignore
            
        return frame, detected_plate

    def process_detected_plate(self, plate_number):
        now = datetime.now()
        now_str = now.strftime('%Y-%m-%d %H:%M:%S')
        
        # Debouncing: skip if detected strictly within last 10 seconds
        if plate_number in self.last_detection:
            if (now - self.last_detection[plate_number]).total_seconds() < 10:
                return
        
        self.last_detection[plate_number] = now
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Feature 4: Bus Matching
        cursor.execute("SELECT * FROM buses WHERE plate_number = ?", (plate_number,))
        bus = cursor.fetchone()
        
        if bus:
            # Feature 5: Entry and Exit Logic
            cursor.execute("SELECT * FROM bus_logs WHERE plate_number = ? ORDER BY id DESC LIMIT 1", (plate_number,))
            last_log = cursor.fetchone()
            
            if not last_log or last_log['status'] == 'Outside':
                # Bus entering - Create new log
                cursor.execute('''
                    INSERT INTO bus_logs (plate_number, bus_number, driver_name, boarding_point, entry_time, status)
                    VALUES (?, ?, ?, ?, ?, 'Inside')
                ''', (plate_number, bus['bus_number'], bus['driver_name'], bus['boarding_point'], now_str))
                print(f"[ENTRY] Bus {bus['bus_number']} ({plate_number}) entered at {now_str}")
            elif last_log['status'] == 'Inside':
                entry_time = datetime.strptime(last_log['entry_time'], '%Y-%m-%d %H:%M:%S')
                # If it's been inside for more than 1 minute, allow exit
                if (now - entry_time).total_seconds() > 60:
                    cursor.execute('''
                        UPDATE bus_logs 
                        SET exit_time = ?, status = 'Outside'
                        WHERE id = ?
                    ''', (now_str, last_log['id']))
                    print(f"[EXIT] Bus {bus['bus_number']} ({plate_number}) exited at {now_str}")
            
            conn.commit()
        conn.close()
