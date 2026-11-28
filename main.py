import os
import time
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

# 3. AJAN 1: İlan Avcısı (İzmir & Antalya Yerinde Zorunlu Yaz Stajı Taraması)
tavily = TavilyClient(api_key=TAVILY_API_KEY)
sorgular = [
    '"Endüstri Mühendisliği" yaz stajı OR zorunlu staj ilanı İzmir',
    '"Endüstri Mühendisliği" yaz stajı OR zorunlu staj ilanı Antalya',
    '"Stajyer" üretim OR planlama OR süreç geliştirme OR veri analizi İzmir',
    '"Stajyer" üretim OR planlama OR kalite OR veri analizi Antalya'
]

bulunan_ilanlar = []
for sorgu in sorgular:
    sonuc = tavily.search(query=sorgu, search_depth="advanced", max_results=5)
    for item in sonuc.get("results", []):
        ozet = item['content'][:500]
        bulunan_ilanlar.append(f"Başlık: {item['title']}\nLink: {item['url']}\nÖzet: {ozet}\n---")

ham_veri = "\n".join(bulunan_ilanlar)

# 4. AJAN 2 & 3: Karar Matrisi ve Minimalist Raporlama (Gemini)
client = genai.Client(api_key=GEMINI_API_KEY)

prompt = f"""
Sen uzman bir Endüstri Mühendisliği Kariyer Koçusun.
Aşağıda internetten toplanan ham veriler ve adayın CV'si yer alıyor.

ADAYIN CV'Sİ:
{cv_metni}

HAM İLAN VERİLERİ:
{ham_veri}

KESİN KURALLAR VE PUANLAMA (100 ÜZERİNDEN):
1. FİLTRELEME: Sadece gerçek, güncel staj ilanlarını al (haber, blog veya genel liste sayfalarını ele). Aynı ilanı tekrarlama.
2. UZAKTAN YASAĞI: Tamamen uzaktan (remote/online) olan stajları KESİNLİKLE ELE. Aday sistemi sahada/ofiste canlı görerek fabrika veya kurumsal şirket içinde zorunlu yaz stajı yapmak istiyor.
3. LOKASYON KURALI: Her ilanın lokasyonunu mutlaka yaz. İlanda şehir açıkça yazıyorsa şehri/ilçeyi belirt; ilanda konum bilgisi hiç geçmiyorsa tam olarak "Konum: İlanda belirtilmemiş" yaz.
4. PUANLAMA MATRİSİ (100 Puan):
   - Konum Uyumu (35 Puan): İzmir veya Antalya içi yerinde (ofis/fabrika) ise 35 puan; konumu belirtilmemişse 15 puan; başka şehir ise 5 puan.
   - Staj & Bölüm Uyumu (30 Puan): 3. sınıf zorunlu yaz stajına uygun, Endüstri Mühendisliği, Üretim/Planlama, Süreç Geliştirme, ERP, Kalite veya Veri Analizi alanındaysa 30 puan.
   - Teknik Yetkinlik Eşleşmesi (35 Puan): CV'deki İleri Excel, Power BI, Python, SQL, İstatistik, AutoCAD/Fusion 360 ve TÜBİTAK/makale projeleriyle örtüşme oranına göre puanla.
5. SIRALAMA: Bulduğun tüm geçerli ilanları en yüksek puandan en düşük puana doğru sırala (sayı sınırı koyma, bulduğun tüm uygun ilanları göster).

TELEGRAM MESAJ FORMATI (GÖZ YORMAYAN, MİNİMALİST DÜZEN):
- Kesinlikle uzun çizgiler (---), gereksiz yıldız işaretleri (**) veya karmaşık semboller kullanma.
- En başa sadece tek satır başlık at:
  📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)

- Her ilanı tam olarak aşağıdaki sade şablonda alt alta yaz ve ilanlar arasına sadece bir boş satır bırak:

1. [Şirket Adı] - [Pozisyon Adı] ([Puan]/100)
📍 Konum: [Şehir / İlçe veya "İlanda belirtilmemiş"]
🔗 Link: [Başvuru Linki]
💡 CV İpucu: [Öne çıkarılacak 1 proje + 1 anahtar kelimeyi tek cümlede yaz]

Sadece bu raporu üret, başka hiçbir açıklama yazma.
"""

modeller = ["gemini-3.8-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash", "gemini-2.5-pro"]
rapor = None

for model_adi in modeller:
    for deneme in range(2):
        try:
            response = client.models.generate_content(
                model=model_adi,
                contents=prompt,
            )
            rapor = response.text
            print(f"Başarıyla kullanıldı: {model_adi}")
            break
        except Exception as e:
            print(f"{model_adi} deneme {deneme+1} hatası: {e}")
            time.sleep(8)
    if rapor:
        break

if not rapor:
    raise RuntimeError("Tüm modeller denendi ancak yanıt alınamadı. Yukarıdaki hata detayını kontrol edin.")

# 5. AJAN 4: Telegram Bildirim Sorumlusu
telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
for i in range(0, len(rapor), 4000):
    requests.post(telegram_url, data={
        "chat_id": TELEGRAM_CHAT_ID,
        "text": rapor[i:i+4000]
    })

print("Ajan görevini başarıyla tamamladı ve Telegram raporu gönderildi!")
