#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
//Wi-Fi adı ve sifresini yazin
const char* ssid = "";    
const char* password = ""; 

ESP8266WebServer server(80);


const int LED_PIN = D4; 

void setup() {
  Serial.begin(115200);
  
  pinMode(LED_PIN, OUTPUT);
  
  digitalWrite(LED_PIN, HIGH);   
  // WiFi Bağlantısı
  Serial.println();
  Serial.print("WiFi Baglaniyor: ");
  Serial.println(ssid);

  WiFi.begin(ssid, password);

  // Bağlanana kadar bekle
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("");
  Serial.println("WiFi Baglandi!");
  Serial.print("IP Adresi: ");
  Serial.println(WiFi.localIP()); 

  // --- Python'dan Gelecek Emirler ---

  // 1. Kapı Aç (Üçgen Geldiğinde)
  server.on("/kapi-ac", []() {
    server.send(200, "text/plain", "Kapi Acildi (UCGEN)");
    Serial.println("Komut: Kapi Aciliyor...");
    
    // LED'i 2 saniye yak
    digitalWrite(LED_PIN, LOW);  // LED YANAR
    delay(2000);
    digitalWrite(LED_PIN, HIGH); // LED SÖNER
  });

  // 2. Alarm Ver (Kare Geldiğinde)
  server.on("/alarm", []() {
    server.send(200, "text/plain", "ALARM (KARE)");
    Serial.println("Komut: ALARM!");
    
    // Görsel Efekt: LED'i 3 saniye yak
    digitalWrite(LED_PIN, LOW);  // LED YANAR
    delay(3000);
    digitalWrite(LED_PIN, HIGH); // LED SÖNER
  });

  server.begin();
  Serial.println("HTTP Sunucusu Baslatildi");
}

void loop() {
  server.handleClient();
}