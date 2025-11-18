# dashboard.py
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO
import json
from datetime import datetime
import time
import os

app = Flask(__name__, static_folder='static')  # ← TAMBAH INI
app.config['SECRET_KEY'] = 'flood_monitor_secret'
socketio = SocketIO(app, cors_allowed_origins="*")

# Storage untuk data sensor
sensor_data = {}
alert_history = []

class DataProcessor:
    def __init__(self):
        self.water_level_history = {}
        self.max_history_points = 50
    
    def process_data(self, data):
        sensor_id = data['sensor_id']
        
        # Simpan data historis
        if sensor_id not in self.water_level_history:
            self.water_level_history[sensor_id] = []
        
        history = self.water_level_history[sensor_id]
        history.append({
            'timestamp': data['timestamp'],
            'water_level': data['water_level'],
            'status': data['status']
        })
        
        # Batasi jumlah data historis
        if len(history) > self.max_history_points:
            self.water_level_history[sensor_id] = history[-self.max_history_points:]
        
        # Cek alert baru
        self.check_alerts(data)
        
        return data
    
    def check_alerts(self, data):
        """Cek dan kirim alert jika status berubah"""
        sensor_id = data['sensor_id']
        current_status = data['status']
        
        # Cek status sebelumnya
        prev_status = sensor_data.get(sensor_id, {}).get('status', 'NORMAL')
        
        if current_status != prev_status and current_status != 'NORMAL':
            alert = {
                'sensor_id': sensor_id,
                'location': data['location'],
                'old_status': prev_status,
                'new_status': current_status,
                'water_level': data['water_level'],
                'timestamp': data['timestamp'],
                'alert_type': 'STATUS_CHANGE'
            }
            alert_history.append(alert)
            
            # Kirim notifikasi real-time
            socketio.emit('new_alert', alert)
            print(f"🚨 ALERT: {data['location']} - {prev_status} → {current_status}")

processor = DataProcessor()

@app.route('/')
def index():
    return render_template('dashboard.html')

# dashboard.py - modifikasi bagian receive_sensor_data
@app.route('/api/data', methods=['POST'])
def receive_sensor_data():
    """Endpoint untuk menerima data dari sensor"""
    try:
        data = request.get_json()
        print(f"📡 Data received from {data['sensor_id']} - {data['location']}: {data['water_level']}cm - {data['status']}")
        
        # Validasi data
        if not data or 'sensor_id' not in data:
            return jsonify({"status": "error", "message": "Invalid data"}), 400
        
        # Process data
        processed_data = processor.process_data(data)
        
        # Simpan data terbaru
        sensor_data[data['sensor_id']] = processed_data
        
        # Kirim update real-time ke semua client
        socketio.emit('sensor_update', processed_data)
        socketio.emit('dashboard_update', get_dashboard_data().get_json())
        
        print(f"✅ Data processed and stored: {data['sensor_id']}")
        return jsonify({"status": "success", "message": "Data received"})
    
    except Exception as e:
        print(f"❌ Error processing data: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route('/api/dashboard-data')
def get_dashboard_data():
    """Mengembalikan data untuk dashboard"""
    try:
        # Hitung statistik
        total_sensors = len(sensor_data)
        
        # Hitung masing-masing status
        normal_count = sum(1 for data in sensor_data.values() if data.get('status') == 'NORMAL')
        waspada_count = sum(1 for data in sensor_data.values() if data.get('status') == 'WASPADA')
        siaga_count = sum(1 for data in sensor_data.values() if data.get('status') == 'SIAGA')
        bahaya_count = sum(1 for data in sensor_data.values() if data.get('status') == 'BAHAYA')
        
        # Data sensor terbaru
        sensors_list = []
        for sensor_id, data in sensor_data.items():
            sensors_list.append({
                'sensor_id': sensor_id,
                'location': data['location'],
                'water_level': data['water_level'],
                'status': data['status'],
                'timestamp': data['timestamp'],
                'last_update': get_time_ago(data['timestamp'])
            })
        
        return jsonify({
            'total_sensors': total_sensors,
            'normal_count': normal_count,
            'waspada_count': waspada_count,
            'siaga_count': siaga_count,
            'bahaya_count': bahaya_count,
            'sensors': sensors_list,
            'alerts': alert_history[-10:],  # 10 alert terakhir
            'history_data': processor.water_level_history
        })
    except Exception as e:
        print(f"❌ Error in dashboard-data: {str(e)}")
        return jsonify({"status": "error", "message": str(e)}), 500

def get_time_ago(timestamp_str):
    """Menghitung waktu sejak update terakhir"""
    try:
        timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        now = datetime.now().replace(tzinfo=timestamp.tzinfo) if timestamp.tzinfo else datetime.now()
        diff = now - timestamp
        
        if diff.total_seconds() < 60:
            return "Baru saja"
        elif diff.total_seconds() < 3600:
            return f"{int(diff.total_seconds() / 60)} menit lalu"
        else:
            return f"{int(diff.total_seconds() / 3600)} jam lalu"
    except:
        return "Unknown"

@socketio.on('connect')
def handle_connect():
    print('Client connected')
    # Kirim data terbaru saat client connect
    socketio.emit('dashboard_update', get_dashboard_data().get_json())

if __name__ == '__main__':
    print("🌊 Flood Monitoring Dashboard Starting...")
    print("📊 Dashboard available at: http://localhost:5003")
    socketio.run(app, debug=True, host='0.0.0.0', port=5003)