# Şekil Tanıma ve IoT Destekli Akıllı Güvenlik Sistemi 🛡️

Bu proje, gerçek zamanlı görüntü sinyalleri üzerinde **Sayısal Sinyal İşleme (DSP)** tekniklerini kullanarak nesne tanımlama yapan ve bir **IoT** birimini (ESP8266) asenkron olarak yöneten uçtan uca bir sistemdir.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![Arduino](https://img.shields.io/badge/Arduino-00979D?style=for-the-badge&logo=arduino&logoColor=white)
![IoT](https://img.shields.io/badge/Hardware-ESP8266-orange?style=for-the-badge&logo=espressif&logoColor=white)

---

##  Uygulama Demosu
Sistemin çalışma prensibini (Üçgen ile giriş, Kare ile alarm) aşağıdaki GIF üzerinden inceleyebilirsiniz.

![Sistem Çalışma Demosu](assets/demo.gif)

---

##  Teknik Mimari ve DSP Süreçleri



Sistem, kamera sinyallerini belirli matematiksel filtrelerden geçirerek kararlı sonuçlar üretir.

### 1. Sinyal Ön İşleme ve Filtreleme
* [cite_start]**Grayscale Dönüşümü:** Renkli sinyal (RGB), $Y=0.299R+0.587G+0.114B$ formülüyle tek kanala indirgenerek işlem yükü %66 azaltılmıştır[cite: 26, 27].
* [cite_start]**Alçak Geçiren Filtre (Gaussian Blur):** (7,7) boyutundaki çekirdek ile yüksek frekanslı gürültüler bastırılmış, sahte kenar tespitleri engellenmiştir[cite: 29, 30, 32].
* [cite_start]**Kenar Tespiti (Sobel Operatörü):** Sinyaldeki ani genlik değişimleri şu formülle hesaplanan gradyan büyüklüğü ile tespit edilir[cite: 39, 41, 49]:
[cite_start]$$G=\sqrt{G_{x}^{2}+G_{y}^{2}}$$ [cite: 50]

### 2. Kararlılık ve İletişim Mekanizması
* [cite_start]**Streak Counter:** Hatalı algılamaları (jitter) önlemek için bir şeklin ancak ardışık **10 kare** boyunca görülmesi şart koşulur[cite: 58, 209].
* [cite_start]**Asenkron Threading:** IoT istekleri (HTTP POST) arka planda gönderilir; bu sayede FPS düşüşü yaşanmaz[cite: 201].

---

##  Proje Yapısı
```text
├── src/                 # Python Kaynak Kodları
│   ├── main.py          # Karar Mekanizması
│   ├── dsp_utils.py     # Manuel DSP Fonksiyonları
│   └── iot_client.py    # Asenkron Haberleşme
├── firmware/            # Gömülü Sistem Kodları
│   └── yuztanimaIoT.ino # ESP8266 Web Server
├── assets/              # Görsel Materyaller (GIF, Image)
└── docs/                # Teknik Raporlar (PDF)

```
---

## Kurulum ve Kullanım

Bağımlılıkları Yükleyin:

```bash
pip install -r requirements.txt

```

IP Yapılandırması: main.py içindeki ESP_IP adresini kendi cihazınıza göre güncelleyin.

Çalıştırın:
```bash
 python src/main.py

 ```

 ## Geliştirici

Mustafa Yeşilay Yazılım Mühendisliği Bölümü - Kütahya Dumlupınar Üniversitesi