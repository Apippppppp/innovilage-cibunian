# sensor_simulator.py
import random
import time
import json
import requests
from datetime import datetime

class FloodSensorSimulator:
    def __init__(self, sensor_id, location):
        self.sensor_id = sensor_id
        self.location = location
        self.base_height = 50  # cm - tinggi normal
        
        # Threshold untuk 4 level
        self.normal_threshold = 100    # < 100 cm = NORMAL
        self.waspada_threshold = 150   # 100-149 cm = WASPADA  
        self.siaga_threshold = 200     # 150-199 cm = SIAGA
        self.bahaya_threshold = 200    # >= 200 cm = BAHAYA
        
    def read_water_level(self):
        """Membaca level air dengan simulasi pola banjir"""
        # Simulasi pola normal, hujan, atau banjir
        scenario = random.choice(['normal', 'hujan_ringan', 'hujan_berat', 'banjir'])
        
        if scenario == 'normal':
            level = self.base_height + random.randint(-10, 30)
        elif scenario == 'hujan_ringan':
            level = self.base_height + random.randint(40, 80)
        elif scenario == 'hujan_berat':
            level = self.base_height + random.randint(90, 140)
        else:  # banjir
            level = self.base_height + random.randint(160, 220)
            
        return {
            'sensor_id': self.sensor_id,
            'location': self.location,
            'water_level': max(10, level),  # minimal 10 cm
            'timestamp': datetime.now().isoformat(),
            'status': self.get_status(level)
        }
    
    def get_status(self, level):
        """Menentukan status berdasarkan level air - 4 LEVEL"""
        if level >= self.bahaya_threshold:
            return 'BAHAYA'
        elif level >= self.siaga_threshold:
            return 'SIAGA'
        elif level >= self.waspada_threshold:
            return 'WASPADA'
        else:
            return 'NORMAL'

class DataSender:
    def __init__(self, dashboard_url="http://127.0.0.1:5003/api/data"):
        self.dashboard_url = dashboard_url
    
    def send_data(self, sensor_data):
        """Mengirim data ke dashboard"""
        try:
            print(f"📡 Mencoba mengirim data ke: {self.dashboard_url}")
            response = requests.post(
                self.dashboard_url,
                json=sensor_data,
                headers={'Content-Type': 'application/json'},
                timeout=5
            )
            print(f"📊 Response Status: {response.status_code}")
            
            if response.status_code == 200:
                return True
            else:
                print(f"❌ Server error: {response.status_code} - {response.text}")
                return False
                
        except requests.exceptions.ConnectionError:
            print("❌ Connection Error: Dashboard tidak aktif atau port salah")
            return False
        except requests.exceptions.Timeout:
            print("❌ Timeout: Dashboard tidak merespons dalam 5 detik")
            return False
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False

def run_sensor_simulation():
    """Menjalankan simulasi sensor"""
    # Buat beberapa sensor di lokasi berbeda
    sensors = [
        FloodSensorSimulator("SENSOR_001", "Hulu Sungai Cianten"),
        FloodSensorSimulator("SENSOR_002", "Hulu Sungai Sukabumi"),
        FloodSensorSimulator("SENSOR_003", "Titik temu kedua hulu sungai")
    ]
    
    sender = DataSender()
    
    print("🚀 Sensor Flood Detection Started...")
    print("📊 Dashboard URL: http://127.0.0.1:5003")
    print("🎯 4 Level Status: NORMAL, WASPADA, SIAGA, BAHAYA")
    print("⏳ Mengirim data setiap 5 detik...")
    
    while True:
        for sensor in sensors:
            data = sensor.read_water_level()
            print(f"📡 Mengirim: {data['location']} - {data['water_level']}cm - {data['status']}")
            
            success = sender.send_data(data)
            
            if success:
                print(f"✅ Data terkirim: {data['location']} - {data['water_level']}cm - {data['status']}")
            else:
                print(f"❌ Gagal mengirim data: {data['location']}")
            
            time.sleep(1)  # Delay antar sensor
        
        print("--- Cycle selesai, tunggu 5 detik ---")
        time.sleep(5)  # Delay antar cycle

if __name__ == '__main__':
    run_sensor_simulation()