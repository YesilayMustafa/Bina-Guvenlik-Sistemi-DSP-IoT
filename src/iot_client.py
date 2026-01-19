"""
IoT Haberleşme Modülü

Bu modül, ESP8266 (NodeMCU) ile HTTP üzerinden haberleşir.
Threading kullanarak ana programı bloklamadan istek gönderir.
"""

import requests
import time
import threading
from datetime import datetime


class IoT_Kontrol:
    def __init__(self, esp8266_base_url: str = "http://10.163.120.33", cooldown: float = 5.0):
        self.base_url = esp8266_base_url.rstrip('/')
        self.cooldown = cooldown
        self.last_kapi_ac_time = 0
        self.last_alarm_time = 0
        self._lock = threading.Lock()  # Thread-safe işlemler için
    
    def _send_request(self, endpoint: str, payload: dict) -> bool:
        url = f"{self.base_url}{endpoint}"
        
        try:
            # Timeout 2 saniyeye düşürüldü (FPS'i olumsuz etkilememesi için)
            response = requests.post(url, json=payload, timeout=2)
            
            if response.status_code == 200:
                return True
            else:
                print(f"✗ ESP8266 yanıt hatası ({endpoint}): {response.status_code}")
                return False
                
        except requests.exceptions.Timeout:
            # Timeout hatası - programı bloklamadan devam et
            print(f"⚠ ESP8266 timeout ({endpoint}): İstek 2 saniye içinde yanıt vermedi")
            return False
        except requests.exceptions.ConnectionError:
            # Bağlantı hatası - programı bloklamadan devam et
            print(f"⚠ ESP8266 bağlantı hatası ({endpoint}): Cihaza ulaşılamıyor")
            return False
        except requests.exceptions.RequestException as e:
            # Diğer hatalar - programı bloklamadan devam et
            print(f"⚠ ESP8266 istek hatası ({endpoint}): {type(e).__name__}")
            return False
    
    def _check_cooldown(self, last_time: float) -> bool:

        current_time = time.time()
        time_since_last = current_time - last_time
        
        if time_since_last < self.cooldown:
            remaining_time = self.cooldown - time_since_last
            return False, remaining_time
        return True, 0
    
    def kapi_ac(self) -> bool:

        with self._lock:
            # Cooldown kontrolü
            can_send, remaining = self._check_cooldown(self.last_kapi_ac_time)
            
            if not can_send:
                print(f"Cooldown aktif (kapi-ac): {remaining:.1f} saniye sonra istek gönderilebilir")
                return False
            
            # Payload hazırla
            payload = {
                "action": "kapi_ac",
                "shape": "Ucgen",
                "timestamp": datetime.now().isoformat()
            }
            
            # Threading ile istek gönder (ana programı bloklamaz)
            def send_in_thread():
                success = self._send_request("/kapi-ac", payload)
                if success:
                    print(f"✓ Kapı açma isteği gönderildi: Üçgen algılandı")
                    self.last_kapi_ac_time = time.time()
            
            thread = threading.Thread(target=send_in_thread, daemon=True)
            thread.start()
            
            return True
    
    def alarm_ver(self) -> bool:

        with self._lock:
            # Cooldown kontrolü
            can_send, remaining = self._check_cooldown(self.last_alarm_time)
            
            if not can_send:
                print(f"Cooldown aktif (alarm): {remaining:.1f} saniye sonra istek gönderilebilir")
                return False
            
            # Payload hazırla
            payload = {
                "action": "alarm",
                "shape": "Kare",
                "timestamp": datetime.now().isoformat()
            }
            
            # Threading ile istek gönder (ana programı bloklamaz)
            def send_in_thread():
                success = self._send_request("/alarm", payload)
                if success:
                    print(f"✓ Alarm isteği gönderildi: Kare algılandı")
                    self.last_alarm_time = time.time()
            
            thread = threading.Thread(target=send_in_thread, daemon=True)
            thread.start()
            
            return True

