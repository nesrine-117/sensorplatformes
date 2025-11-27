import json
from channels.generic.websocket import AsyncWebsocketConsumer

class SensorConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add(
            'sensor_updates',
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            'sensor_updates',
            self.channel_name
        )

    async def sensor_data_update(self, event):
        await self.send(text_data=json.dumps({
            'type': 'sensor_update',
            'sensor_id': event['sensor_id'],
            'sensor_name': event['sensor_name'],
            'value': event['value'],
            'unit': event['unit'],
            'timestamp': event['timestamp'],
            'alerts': event.get('alerts', [])
        }))