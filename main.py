import os
import requests
from tavily import TavilyClient
from google import genai

# 1. Gizli Kasadan (Secrets) Anahtarları Al
TAVILY_API_KEY = os.environ["TAVILY_API_KEY"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# 2. CV Dosyasını Oku
with open("cv.txt", "r", encoding="utf-8") as f:
    cv_metni = f.read()

# 3. AJAN 1: İlan Avcısı (Güncel Hedeflerine Göre Genişletilmiş Arama)
tavily = TavilyClient(api_key=TAVILY_API_KEY)
sorgular = [
    '"Endüstri Mühendisliği" kısa dönem OR zorunlu staj ilanı İzmir OR Antalya OR Uzaktan',
    '"Veri Analizi" OR "Ürün Yönetimi" OR "Dijital Dönüşüm" OR "ERP" staj ilanı Türkiye',
    '"İş Analisti" OR "Süreç Geliştirme" stajyer ilanı İzmir OR Antalya OR Remote'
]

bulunan_ilanlar = []
for sorgu in sorgular:
    sonuc = tavily.search(query=sorgu, search_depth="advanced", max_results=5)
    for item in sonuc.get("results", []):
        bulunan_ilanlar.append(f"Başlık: {item['title']}\nLink: {item['url']}\nÖzet: {item['content']}\n---")

ham_veri = "\n".join(bulunan_ilanlar)

# 4. AJAN 2 & 3: Endüstri Mühendisliği Karar Matrisi ve CV Koçu (Gemini)
client = genai.Client(api_key=GEMINI_API_KEY)

prompt = f"""
Sen uzman bir Kariyer Koçu ve Endüstri Mühendisliği Süreç Analistisin.
Aşağıda internetten toplanan ham staj ilanı verileri ve adayın güncel CV'si yer alıyor.

ADAYIN CV'Sİ:
{cv_metni}

HAM İLAN VERİLERİ:
{ham_veri}

GÖREVİN (Çok Kriterli Karar Verme Modeli):
1. Veriler arasından gerçek, güncel staj ilanlarını ayıkla (haber, blog, genel kariyer rehberi veya alakasız sayfaları ele). Aynı ilanı birden fazla kez gösterme.
2. Her ilanı adayın hedeflerine göre 100 üzerinden puanla:
   - Şehir / Çalışma Şekli Uyumu (30 Puan): İzmir, Antalya veya Uzaktan (Remote) ise 30 puan; diğer şehirler 10 puan.
   - Pozisyon & Staj Türü Uyumu (30 Puan): Kısa dönem / zorunlu staj olup; Endüstri Mühendisliği, Veri Analitiği, Ürün Yönetimi (Product Management/Ownership), Dijital Dönüşüm, Süreç Geliştirme veya ERP/Sistem Analizi alanlarındaysa 30 puan. (Ağır saha/üretim operatörlüğü ağırlıklıysa 10 puan ver).
   - Teknik Yetkinlik Eşleşmesi (40 Puan): CV'deki İleri Excel, Power BI, Python, SQL, İstatistik/Yapay Zeka, Proje Yönetimi (Agile/Scrum) ve Çok Kriterli Karar Verme (AHP) yetkinlikleriyle örtüşme oranına göre puanla.
3. Sadece **70 puan ve üzeri** alan ilanları seç (Eğer 70 üzeri yoksa en yüksek puanlı 2 ilanı seç).
4. Seçilen her ilan için Telegram mesajı formatında (kısa, net, okunaklı) şunları yaz:
   - 📌 Şirket / Pozisyon Adı ve Uygunluk Skoru (Örn: 88/100)
   - 🔗 Başvuru Linki
   - 🎯 CV Optimizasyon Tavsiyesi: Bu ilana başvurmadan önce CV'deki hangi proje (TÜBİTAK 2209-B, Kestirimci Bakım Makalesi veya Bionluk Dashboardları) öne çıkarılmalı ve hangi anahtar kelime eklenmeli/vurgulanmalı? (2 madde)

Sadece nihai Telegram raporunu yaz, giriş-çıkış gevezeliği yapma.
"""

import time

rapor = None
for deneme in range(3):
    try:
        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
        )
        rapor = response.text
        break
    except Exception as e:
        if deneme < 2:
            time.sleep(10)
        else:
            raise e

# 5. AJAN 4: Telegram Bildirim Sorumlusu
telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
for i in range(0, len(rapor), 4000):
    requests.post(telegram_url, data={
        "chat_id": TELEGRAM_CHAT_ID,
        "text": rapor[i:i+4000]
    })

print("Ajan görevini başarıyla tamamladı ve Telegram raporu gönderildi!")
