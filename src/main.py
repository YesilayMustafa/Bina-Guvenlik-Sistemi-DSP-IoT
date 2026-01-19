"""
Main Control Loop - DSP & IoT Entegrasyonu
Kamera akışını işleyerek Streak Counter üzerinden IoT tetiklemelerini yönetir.
"""

import cv2
import numpy as np
from dsp_utils import DSP_Isleyici
from iot_client import IoT_Kontrol
from typing import Tuple, List

# ---------------------------------------------------------
# AYARLAR
# ---------------------------------------------------------
ESP_IP = "http://10.163.120.33"  
MIN_CONTOUR_AREA = 1000  # Çok küçük gürültüleri filtrelemek için minimum alan

# Streak Counter Ayarı (Kararlılık için)
SHAPE_STREAK_THRESHOLD = 10  # Bir şeklin IoT komutu göndermesi için gereken kare sayısı


class StreakCounter:
    """
    Stabilizasyon Filtresi: Anlık gürültü kaynaklı hatalı tetiklemeleri engeller.
    """
    
    def __init__(self):
        self.triangle_streak = 0
        self.square_streak = 0
        self.triangle_triggered = False  # Üçgen için IoT komutu gönderildi mi?
        self.square_triggered = False   # Kare için IoT komutu gönderildi mi?
    
    def update_triangle(self, detected: bool) -> bool:

        if detected:
            self.triangle_streak += 1
            self.square_streak = 0  # Kare streak'ini sıfırla
            self.square_triggered = False  # Kare flag'ini sıfırla
        else:
            self.triangle_streak = 0
            self.triangle_triggered = False  # Üçgen kaybolduğunda flag'i sıfırla
        
        # Şekil en az SHAPE_STREAK_THRESHOLD kare boyunca görülürse ve daha önce tetiklenmediyse IoT komutu ver
        if self.triangle_streak >= SHAPE_STREAK_THRESHOLD and not self.triangle_triggered:
            self.triangle_triggered = True
            return True
        
        return False
    
    def update_square(self, detected: bool) -> bool:

        if detected:
            self.square_streak += 1
            self.triangle_streak = 0  # Üçgen streak'ini sıfırla
            self.triangle_triggered = False  # Üçgen flag'ini sıfırla
        else:
            self.square_streak = 0
            self.square_triggered = False  # Kare kaybolduğunda flag'i sıfırla
        
        # Şekil en az SHAPE_STREAK_THRESHOLD kare boyunca görülürse ve daha önce tetiklenmediyse IoT komutu ver
        if self.square_streak >= SHAPE_STREAK_THRESHOLD and not self.square_triggered:
            self.square_triggered = True
            return True
        
        return False


class GuvenlikSistemi:

    
    def __init__(self):
        self.dsp = DSP_Isleyici()
        self.iot = IoT_Kontrol(esp8266_base_url=ESP_IP, cooldown=5.0)
        self.streak_counter = StreakCounter()
        
        print("=" * 60)
        print("Bina Güvenlik Sistemi Başlatıldı (DSP - Şekil Tanıma)")
        print("=" * 60)
        print("Kurallar:")
        print("  - Üçgen (3 köşe) = Anahtar -> Kapı Açılır")
        print("  - Kare/Dikdörtgen (4 köşe) = Tehdit -> Alarm Verilir")
        print(f"  - Kararlılık filtresi: Aynı şekil {SHAPE_STREAK_THRESHOLD} kare boyunca görülürse IoT komutu gönderilir")
        print("=" * 60)
        print("Kontroller:")
        print("  - 'q' tuşu: Çıkış")
        print("=" * 60)
    
    def detect_shapes(self, frame: np.ndarray) -> List[Tuple]:

        # DSP Pipeline'ını kullanarak şekilleri tespit et
        detected_shapes = self.dsp.detect_and_classify_shapes(frame, MIN_CONTOUR_AREA)
        return detected_shapes
    
    def process_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:

        display_frame = frame.copy()
        
        try:
            # 1. Şekil Tespiti (DSP pipeline)
            detected_shapes = self.detect_shapes(frame)
            
            triangle_detected = False
            square_detected = False
            
            # Şekilleri görselleştir
            for contour, shape_type, center in detected_shapes:
                # Renk belirleme: Üçgen = Yeşil, Kare = Kırmızı
                if shape_type == "Ucgen":
                    color = (0, 255, 0)  # Yeşil (BGR formatında)
                    triangle_detected = True
                    label = "Giris Izni"
                elif shape_type == "Kare":
                    color = (0, 0, 255)  # Kırmızı (BGR formatında)
                    square_detected = True
                    label = "Yasakli Obje"
                else:
                    continue
                
                # Şeklin etrafını çiz
                cv2.drawContours(display_frame, [contour], -1, color, 3)
                
                # Şeklin ortasına ismini yaz
                if center is not None:
                    cv2.putText(display_frame, label, 
                               (center[0] - 60, center[1]), 
                               cv2.FONT_HERSHEY_SIMPLEX, 
                               0.7, color, 2)
                    cv2.putText(display_frame, shape_type, 
                               (center[0] - 40, center[1] + 25), 
                               cv2.FONT_HERSHEY_SIMPLEX, 
                               0.5, color, 2)
            
            # Streak counter (kararlılık filtresi) güncelle ve IoT tetikle
            if self.streak_counter.update_triangle(triangle_detected):
                print("Geçiş objesi tespit edildi (Üçgen) -> Kapı açılıyor...")
                self.iot.kapi_ac()
            
            if self.streak_counter.update_square(square_detected):
                print("Yasakli obje tespit edildi (Kare/Dikdörtgen) -> Alarm veriliyor...")
                self.iot.alarm_ver()
            # İstatistikleri göster
            stats_lines = [
                f"Sekiller: Ucgen={triangle_detected}, Kare={square_detected}",
                f"Streak: Ucgen={self.streak_counter.triangle_streak}/{SHAPE_STREAK_THRESHOLD}, Kare={self.streak_counter.square_streak}/{SHAPE_STREAK_THRESHOLD}",
            ]
            
            y_offset = 30
            for line in stats_lines:
                cv2.putText(display_frame, line, (10, y_offset), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                y_offset += 25
            
        except Exception:
            pass
        
        # DSP Analiz Görüntüleri (Low-Pass ve High-Pass)
        try:
            blurred_frame, edges_frame = self.dsp.get_processed_frame(frame)
            cv2.putText(blurred_frame, "Low-Pass Filter (Gaussian Blur)", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(edges_frame, "High-Pass / Edge Detection (Canny)", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        except Exception:
            blurred_frame = np.zeros_like(frame)
            edges_frame = np.zeros_like(frame)
            cv2.putText(edges_frame, "DSP Hata", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        return display_frame, blurred_frame, edges_frame
    
    def run(self):
        """Ana program döngüsü"""
        # Kamera başlat
        video_capture = cv2.VideoCapture(0)
        
        if not video_capture.isOpened():
            print("HATA: Kamera açılamadı! (0 yerine 1 deneyin)")
            return
        
        print("Kamera başlatıldı. Sistem çalışıyor...")
        
        while True:
            ret, frame = video_capture.read()
            if not ret: 
                print("Hata: Frame okunamadı!")
                break
            
            try:
                # Frame'i işle
                display_frame, blurred_frame, edges_frame = self.process_frame(frame)
                
                # Üç pencereyi göster: Orijinal, Bulanıklaştırılmış, Kenar Tespiti
                cv2.imshow('Orijinal Goruntu', display_frame)
                cv2.imshow('Low-Pass (Gaussian Blur) - Bulanik Goruntu', blurred_frame)
                cv2.imshow('High-Pass (Canny) - Kenar Tespiti', edges_frame)
                
            except Exception as e:
                print(f"Frame işleme hatası: {e}")
            
            # Klavye kontrolü
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            # Ek kontroller gerekirse buraya eklenebilir
        
        # Temizlik
        video_capture.release()
        cv2.destroyAllWindows()
        print("Program sonlandırıldı.")


if __name__ == "__main__":
    GuvenlikSistemi().run()
