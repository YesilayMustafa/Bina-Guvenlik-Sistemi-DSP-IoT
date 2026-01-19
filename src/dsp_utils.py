"""
Core DSP Pipeline - Şekil Tanıma Modülü
Görüntü verisi üzerinde düşük ve yüksek geçiren filtreleme operasyonlarını yönetir.
"""

import cv2
import numpy as np
from typing import List, Tuple, Optional


class DSP_Isleyici:
    
    def __init__(self):
        """DSP İşleyici başlatıcı"""
        # Kenar tespiti (Edge Detection) için standart Sobel operatörleri
        self.edge_kernel_x = np.array(
            [
                [-1, 0, 1],
                [-2, 0, 2],
                [-1, 0, 1],
            ],
            dtype=np.float32,
        )

        self.edge_kernel_y = np.array(
            [
                [-1, -2, -1],
                [0, 0, 0],
                [1, 2, 1],
            ],
            dtype=np.float32,
        )

        
        self.sharpen_kernel = np.array(
            [
                [0, -1, 0],
                [-1, 5, -1],
                [0, -1, 0],
            ],
            dtype=np.float32,
        )
    
    def detect_and_classify_shapes(self, frame: np.ndarray, min_area: int = 1000) -> List[Tuple]:
        """
        Görüntü sinyalini işleyip geometrik öznitelik çıkarımı yapar.
        Pipeline: Grayscale -> Gaussian Blur (LPF) -> Canny (HPF) -> Contour Analysis
        """
        # İşlem yükünü azaltmak için Gray-scale dönüşümü
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)  
        # Yüksek frekanslı gürültüyü bastırmak için 7x7 Gaussian çekirdeği
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)
        edges = cv2.Canny(blurred, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detected_shapes = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < min_area:
                continue
            # Nesne boyutuna göre adaptif epsilon hesabı (Daha kararlı sınıflandırma için)
            perimeter = cv2.arcLength(contour, True)
            if area < 3000:
                epsilon_factor = 0.015
            elif area < 10000:
                epsilon_factor = 0.02
            else:
                epsilon_factor = 0.025
            epsilon = epsilon_factor * perimeter
            approx = cv2.approxPolyDP(contour, epsilon, True)
            
            # Köşe sayısına göre şekil sınıflandırma
            vertices = len(approx)
            shape_type = None
            
            if vertices == 3:
                shape_type = "Ucgen"
            elif vertices == 4:
                shape_type = "Kare"
            else:
                continue
            
            # Şeklin merkezini hesapla (görselleştirme için)
            M = cv2.moments(contour)
            if M["m00"] != 0:
                center_x = int(M["m10"] / M["m00"])
                center_y = int(M["m01"] / M["m00"])
                center = (center_x, center_y)
            else:
                center = None
            
            detected_shapes.append((contour, shape_type, center))
        
        return detected_shapes
    
    def get_processed_frame(self, frame: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:

        # 1. Griye çevir
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 2. Gürültü temizle (Low-Pass Filter: Gaussian Blur)
        # Not: (7, 7) kernel ile daha güçlü yumuşatma yapıyoruz.
        blurred = cv2.GaussianBlur(gray, (7, 7), 0)
        
        # 3. Canny Edge Detection (High-Pass Filter / Edge Detection)
        edges = cv2.Canny(blurred, 50, 150)
        
        # Görselleştirme için 3 kanallı hale getir
        blurred_bgr = cv2.cvtColor(blurred, cv2.COLOR_GRAY2BGR)
        edges_colored = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        
        return blurred_bgr, edges_colored
    
    def downsample_image(self, frame: np.ndarray, scale: float = 0.5) -> np.ndarray:

        if scale <= 0 or scale >= 1:
            raise ValueError("Scale değeri 0 ile 1 arasında olmalıdır")
        
        # Orijinal boyutları al
        height, width = frame.shape[:2]
        
        # Yeni boyutları hesapla (örnekleme oranına göre)
        new_width = int(width * scale)
        new_height = int(height * scale)
        
        # Örnekleme işlemi: Her N pikselden birini alarak görüntüyü küçült
        # Bu, sinyal işlemedeki "downsampling" işlemidir
        step_x = 1 / scale
        step_y = 1 / scale
        
        # Manuel örnekleme: Belirli aralıklarla pikselleri seç
        # Ödev gereksinimi: Manuel piksel döngüsü kullanılıyor
        sampled_frame = np.zeros((new_height, new_width, frame.shape[2]), dtype=frame.dtype)
        
        for i in range(new_height):
            for j in range(new_width):
                # Orijinal görüntüdeki karşılık gelen piksel konumunu hesapla
                orig_i = int(i * step_y)
                orig_j = int(j * step_x)
                
                # Sınır kontrolü
                if orig_i < height and orig_j < width:
                    sampled_frame[i, j] = frame[orig_i, orig_j]
        
        return sampled_frame

    def apply_convolution(
        self,
        frame: np.ndarray,
        kernel: Optional[np.ndarray] = None,
        mode: str = "edge",
    ) -> np.ndarray:
        """
        2B Konvolüsyon Operasyonu (Manuel Implementasyon)
        Sinyal işleme mantığını doğrulamak için döngü tabanlı hesaplama yapar.
        """
        # Görüntüyü gri tonlamalıya çevir (konvolüsyon genelde gri tonlamalı görüntülerde yapılır)
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame.copy()
        
        # Kernel seçimi
        if kernel is None:
            if mode == "edge":
                # Sobel edge detection için X ve Y kernel'lerini birleştir
                kernel = self.edge_kernel_x
            elif mode == "sharpen":
                kernel = self.sharpen_kernel
            else:
                kernel = self.edge_kernel_x
        
        # Kernel boyutlarını al
        k_height, k_width = kernel.shape
        k_center_y = k_height // 2
        k_center_x = k_width // 2
        
        # Görüntü boyutlarını al
        img_height, img_width = gray.shape
        
        # Çıktı görüntüsünü başlat (float32 formatında, daha sonra uint8'e çevrilecek)
        output = np.zeros_like(gray, dtype=np.float32)
        
        # Konvolüsyon işlemi: Kernel'i görüntü üzerinde kaydır
        # Ödev gereksinimi: Manuel piksel döngüsü kullanılıyor
        for i in range(k_center_y, img_height - k_center_y):
            for j in range(k_center_x, img_width - k_center_x):
                # Kernel altındaki görüntü bölgesini al
                region = gray[i - k_center_y:i + k_center_y + 1, 
                             j - k_center_x:j + k_center_x + 1]
                
                # Element-wise çarpım ve toplam (konvolüsyon işlemi)
                # Bu, kernel ile görüntü bölgesinin nokta çarpımıdır
                conv_value = np.sum(region * kernel)
                
                # Değeri çıktıya yaz
                output[i, j] = conv_value
        
        # Eğer Sobel edge detection yapılıyorsa, X ve Y yönlerini birleştir
        if mode == "edge" and kernel is self.edge_kernel_x:
            # Y yönü için de konvolüsyon yap
            output_y = np.zeros_like(gray, dtype=np.float32)
            for i in range(k_center_y, img_height - k_center_y):
                for j in range(k_center_x, img_width - k_center_x):
                    region = gray[i - k_center_y:i + k_center_y + 1, 
                                 j - k_center_x:j + k_center_x + 1]
                    conv_value = np.sum(region * self.edge_kernel_y)
                    output_y[i, j] = conv_value
            
            # X ve Y yönlerinin karekökünü al (gradyan büyüklüğü)
            output = np.sqrt(output**2 + output_y**2)
        
        # Değerleri 0-255 aralığına normalize et
        output = np.abs(output)  # Mutlak değer
        output = np.clip(output, 0, 255)  # 0-255 aralığına sınırla
        
        # Float32'den uint8'e çevir
        output = output.astype(np.uint8)
        
        return output
    
    def apply_sobel_edge_detection(self, frame):
  
        # 1. Gürültü Azaltma (Low-Pass Filter)
        blurred = cv2.GaussianBlur(frame, (3, 3), 0)
        
        # 2. Gri Seviyeye Dönüşüm
        gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)

        # 3. Sobel Operatörü (X ve Y yönünde türev alma)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3) # Dikey kenarlar
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3) # Yatay kenarlar

        # 4. Gradyan Büyüklüğünü Hesaplama (Hipotenüs)
        magnitude = cv2.magnitude(sobelx, sobely)
        
        # Görüntüleme için 0-255 arasına sıkıştır ve uint8 yap
        magnitude = np.uint8(np.absolute(magnitude))
        
        return magnitude
