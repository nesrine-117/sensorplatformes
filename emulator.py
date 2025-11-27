import random
import time
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from .models import Sensor, SensorData, Alert
from django.utils import timezone
from django.db import transaction

class SensorEmulator:
    def __init__(self):
        self.channel_layer = get_channel_layer()
        self.last_values = {}
        self.data_count = 0
    
    def generate_sensor_data(self, sensor):
        if sensor.type == 'temperature':
            base_value = 22
            variation = 8
        elif sensor.type == 'humidity':
            base_value = 50
            variation = 25
        elif sensor.type == 'pressure':
            base_value = 1013
            variation = 20
        elif sensor.type == 'voltage':
            base_value = 220
            variation = 15
        elif sensor.type == 'current':
            base_value = 10
            variation = 5
        else:
            base_value = 0
            variation = 10
        
        last_value = self.last_values.get(sensor.id, base_value)
        new_value = last_value + random.uniform(-2, 2)
        
        # Ensure value stays within reasonable bounds
        if sensor.type == 'temperature':
            new_value = max(-10, min(50, new_value))
        elif sensor.type == 'humidity':
            new_value = max(0, min(100, new_value))
        elif sensor.type == 'pressure':
            new_value = max(950, min(1050, new_value))
        elif sensor.type == 'voltage':
            new_value = max(200, min(250, new_value))
        elif sensor.type == 'current':
            new_value = max(0, min(20, new_value))
        
        self.last_values[sensor.id] = new_value
        return round(new_value, 2)
    
    def check_alert_conditions(self, sensor, value):
        """Check if value triggers alerts and create them"""
        alerts_created = []
        
        # Check if value is outside acceptable range
        if value < sensor.min_value:
            # Check if there's already an unread min alert
            existing_alert = Alert.objects.filter(
                sensor=sensor,
                is_read=False,
                alert_type='min'
            ).first()
            
            if not existing_alert:
                alert = Alert.objects.create(
                    sensor=sensor,
                    alert_type='min',
                    value=value,
                    message=f"Sensor {sensor.name} value {value}{sensor.unit} is below minimum threshold {sensor.min_value}{sensor.unit}"
                )
                alerts_created.append(alert)
                print(f"🚨 MIN ALERT created for {sensor.name}: {value}{sensor.unit} < {sensor.min_value}{sensor.unit}")
                
        elif value > sensor.max_value:
            # Check if there's already an unread max alert
            existing_alert = Alert.objects.filter(
                sensor=sensor,
                is_read=False,
                alert_type='max'
            ).first()
            
            if not existing_alert:
                alert = Alert.objects.create(
                    sensor=sensor,
                    alert_type='max',
                    value=value,
                    message=f"Sensor {sensor.name} value {value}{sensor.unit} is above maximum threshold {sensor.max_value}{sensor.unit}"
                )
                alerts_created.append(alert)
                print(f"🚨 MAX ALERT created for {sensor.name}: {value}{sensor.unit} > {sensor.max_value}{sensor.unit}")
        
        return alerts_created
    
    def emulate_sensors(self):
        active_sensors = Sensor.objects.filter(is_active=True)
        print(f"🔄 Emulating {active_sensors.count()} sensors...")
        
        for sensor in active_sensors:
            value = self.generate_sensor_data(sensor)
            
            # Save sensor data with explicit transaction
            try:
                with transaction.atomic():
                    sensor_data = SensorData.objects.create(sensor=sensor, value=value)
                    self.data_count += 1
                    
                    # Check for and create alerts
                    alerts = self.check_alert_conditions(sensor, value)
                    
                    print(f"📊 {sensor.name}: {value}{sensor.unit} (Alerts: {len(alerts)})")
                    
            except Exception as e:
                print(f"❌ ERROR saving data for {sensor.name}: {e}")
                continue