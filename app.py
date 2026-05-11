from flask import Flask, render_template, request, jsonify, Response, send_file  # type: ignore
import cv2  # type: ignore
import csv
import io
import sqlite3
from datetime import datetime, timedelta
from database import get_db_connection, init_db  # type: ignore
from detector import BusDetector  # type: ignore
import traceback

app = Flask(__name__)

# Initialize DB
init_db()

# Initialize the detector
detector = BusDetector()

@app.route('/')
def dashboard():
    return render_template('index.html')

@app.route('/buses')
def buses_page():
    return render_template('buses.html')

@app.route('/reports')
def reports_page():
    return render_template('reports.html')

# --- API Endpoints for Bus Registration (Feature 1) ---

@app.route('/api/buses', methods=['GET'])
def get_buses():
    conn = get_db_connection()
    buses = conn.execute('SELECT * FROM buses ORDER BY created_at DESC').fetchall()
    conn.close()
    return jsonify([dict(x) for x in buses])

@app.route('/api/buses', methods=['POST'])
def add_bus():
    data = request.json
    bus_number = data.get('bus_number')
    plate_number = data.get('plate_number')
    driver_name = data.get('driver_name')
    boarding_point = data.get('boarding_point')
    
    if not all([bus_number, plate_number, driver_name, boarding_point]):
        return jsonify({'error': 'All fields are required'}), 400
        
    try:
        conn = get_db_connection()
        conn.execute('INSERT INTO buses (bus_number, plate_number, driver_name, boarding_point) VALUES (?, ?, ?, ?)',
                     (bus_number, plate_number, driver_name, boarding_point))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Bus added successfully'}), 201
    except sqlite3.IntegrityError:
        return jsonify({'error': 'Plate number already exists'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/buses/<int:id>', methods=['PUT'])
def edit_bus(id):
    data = request.json
    bus_number = data.get('bus_number')
    plate_number = data.get('plate_number')
    driver_name = data.get('driver_name')
    boarding_point = data.get('boarding_point')
    
    try:
        conn = get_db_connection()
        conn.execute('''
            UPDATE buses 
            SET bus_number = ?, plate_number = ?, driver_name = ?, boarding_point = ?
            WHERE id = ?
        ''', (bus_number, plate_number, driver_name, boarding_point, id))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Bus updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/buses/<int:id>', methods=['DELETE'])
def delete_bus(id):
    try:
        conn = get_db_connection()
        conn.execute('DELETE FROM buses WHERE id = ?', (id,))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Bus deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# --- API Endpoints for Dashboard (Feature 7) ---

@app.route('/api/logs', methods=['GET'])
def get_logs():
    conn = get_db_connection()
    logs = conn.execute('SELECT * FROM bus_logs ORDER BY id DESC LIMIT 50').fetchall()
    conn.close()
    return jsonify([dict(x) for x in logs])

@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db_connection()
    total_buses = conn.execute('SELECT COUNT(*) FROM buses').fetchone()[0]
    inside_campus = conn.execute('SELECT COUNT(*) FROM bus_logs WHERE status = "Inside"').fetchone()[0]
    conn.close()
    return jsonify({
        'total_registered': total_buses,
        'inside_campus': inside_campus
    })

# --- Live Camera Feed (Feature 6) ---

def gen_frames():
    # Use 0 for webcam with DSHOW backend for better Windows compatibility
    camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    
    # Check if camera opened successfully
    if not camera.isOpened():
        print("Error: Could not open camera.")
        return

    while True:
        success, frame = camera.read()
        if not success:
            print("Failed to grab frame.")
            break
        else:
            # Try to read the newest frame from the detector
            processed_frame, _ = detector.process_frame(frame)
            ret, buffer = cv2.imencode('.jpg', processed_frame)
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    
    camera.release()

@app.route('/video_feed')
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# --- Report Generation (Feature 8) ---

@app.route('/api/reports/export')
def export_report():
    report_type = request.args.get('type', 'daily')
    conn = get_db_connection()
    
    now = datetime.now()
    if report_type == 'daily':
        start_date = now.replace(hour=0, minute=0, second=0).strftime('%Y-%m-%d %H:%M:%S')
    elif report_type == 'weekly':
        start_date = (now - timedelta(days=7)).strftime('%Y-%m-%d %H:%M:%S')
    else:
        start_date = '1970-01-01 00:00:00'
        
    query = 'SELECT * FROM bus_logs WHERE entry_time >= ? ORDER BY entry_time DESC'
    logs = conn.execute(query, (start_date,)).fetchall()
    conn.close()
    
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['Date', 'Bus Number', 'Plate Number', 'Driver Name', 'Boarding Point', 'Entry Time', 'Exit Time', 'Status'])
    
    for log in logs:
        # Extract date from entry_time
        date_str = log['entry_time'].split(' ')[0] if log['entry_time'] else ''
        cw.writerow([
            date_str,
            log['bus_number'],
            log['plate_number'],
            log['driver_name'],
            log['boarding_point'],
            log['entry_time'],
            log['exit_time'] if log['exit_time'] else 'N/A',
            log['status']
        ])
        
    output = si.getvalue()
    si.close()
    
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-disposition": f"attachment; filename={report_type}_report_{now.strftime('%Y%m%d')}.csv"}
    )

if __name__ == '__main__':
    app.run(debug=True, threaded=True, port=5000, host='0.0.0.0')
