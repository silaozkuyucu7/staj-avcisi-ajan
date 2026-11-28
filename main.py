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

# 3. AJAN 1: İlan Avcısı (Sadece Tekil İlan Sayfalarını Hedefler)
tavily = TavilyClient(api_key=TAVILY_API_KEY)
sorgular = [
    'site:tr.linkedin.com/jobs/view "staj" OR "intern" İzmir',
    'site:tr.linkedin.com/jobs/view "staj" OR "intern" Antalya',
    '"Endüstri Mühendisliği" zorunlu yaz stajı başvurusu İzmir',
    '"Endüstri Mühendisliği" zorunlu yaz stajı başvurusu Antalya'
]

# Genel arama/liste sayfalarını engelleyen kara liste
yasakli_url_parcalari = ["/q-", "/jobs?", "search", "is-ilanlari", "staj-ilanlari", "/in/"]

bulunan_ilanlar = []
for sorgu in sorgular:
    sonuc = tavily.search(query=sorgu, search_depth="advanced", max_results=6)
    for item in sonuc.get("results", []):
        url = item["url"]
        if any(yasak in url.lower() for yasak in yasakli_url_parcalari):
            continue
        ozet = item["content"][:500]
        bulunan_ilanlar.append(f"Başlık: {item['title']}\nLink: {url}\nÖzet: {ozet}\n---")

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
1. TEKİL İLAN VE DOĞRU LİNK KURALI: Linke tıklandığında DOĞRUDAN o şirketin o pozisyonunun ilanı açılmalıdır. İçinde onlarca farklı şirketin ilanı alt alta sıralanan genel arama sayfalarını, haberleri veya kişisel LinkedIn profillerini KESİNLİKLE ELE.
2. UZAKTAN YASAĞI: Tamamen uzaktan (remote/online) olan stajları KESİNLİKLE ELE. Aday sistemi sahada/ofiste canlı görerek fabrika veya kurumsal şirket içinde zorunlu yaz stajı yapmak istiyor.
3. ŞEHİR KURALI: İstanbul, Ankara, Bursa gibi diğer şehirlerin ilanlarını KESİNLİKLE ELE. Sadece **İzmir** veya **Antalya** içindeki yerinde ilanları (veya konumu hiç belirtilmemiş kurumsal programları) al.
4. LOKASYON YAZIMI: İlanda şehir açıkça yazıyorsa şehri/ilçeyi belirt; konum bilgisi hiç geçmiyorsa tam olarak "Konum: İlanda belirtilmemiş" yaz.
5. PUANLAMA MATRİSİ (100 Puan):
   - Konum Uyumu (35 Puan): İzmir veya Antalya içi yerinde (ofis/fabrika) ise 35 puan; konumu belirtilmemişse 15 puan.
   - Staj & Bölüm Uyumu (30 Puan): 3. sınıf zorunlu yaz stajına uygun, Endüstri Mühendisliği, Üretim/Planlama, Süreç Geliştirme, ERP, Kalite veya Veri Analizi alanındaysa 30 puan.
   - Teknik Yetkinlik Eşleşmesi (35 Puan): CV'deki İleri Excel, Power BI, Python, SQL, İstatistik, AutoCAD/Fusion 360 ve TÜBİTAK/makale projeleriyle örtüşme oranına göre puanla.
6. SIRALAMA: Bulduğun tüm geçerli ilanları en yüksek puandan en düşük puana doğru sırala.

TELEGRAM MESAJ FORMATI (GÖZ YORMAYAN, MİNİMALİST DÜZEN):
- Kesinlikle uzun çizgiler (---), gereksiz yıldız işaretleri (**) veya karmaşık semboller kullanma.
- En başa sadece tek satır başlık at:
  📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)

- Her ilanı tam olarak aşağıdaki sade şablonda alt alta yaz ve ilanlar arasına sadece bir boş satır bırak:

1. [Şirket Adı] - [Pozisyon Adı] ([Puan]/100)
📍 Konum: [Şehir / İlçe veya "İlanda belirtilmemiş"]
🔗 Link: [Başvuru Linki]
💡 CV İpucu: [Öne çıkarılacak 1 proje + 1 anahtar kelimeyi tek cümlede yaz]

Eğer kriterlere uyan tekil ilan bulunamadıysa sadece "Bugün İzmir ve Antalya için kriterlere uygun yeni tekil staj ilanı bulunamadı." yaz. Başka hiçbir açıklama ekleme.
"""

modeller = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-pro-preview"]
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
    raise RuntimeError("Tüm modeller denendi ancak yanıt alınamadı.")

# 5. AJAN 4: Telegram Bildirim Sorumlusu
telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
for i in range(0, len(rapor), 4000):
    requests.post(telegram_url, data={
        "chat_id": TELEGRAM_CHAT_ID,
        "text": rapor[i:i+4000]
    })

print("Ajan görevini başarıyla tamamladı ve Telegram raporu gönderildi!")
