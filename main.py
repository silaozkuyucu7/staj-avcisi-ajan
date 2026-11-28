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

# 3. AJAN 1: İlan Avcısı (Sadece Son 30 Gün + Açık İlan Doğrulamalı)
tavily = TavilyClient(api_key=TAVILY_API_KEY)
sorgular = [
    'site:tr.linkedin.com/jobs/view ("staj" OR "intern" OR "3. sınıf") İzmir',
    'site:tr.linkedin.com/jobs/view ("staj" OR "intern" OR "3. sınıf") Antalya',
    'site:youthall.com ("staj" OR "3. sınıf" OR "zorunlu staj") İzmir OR Antalya',
    'site:kariyer.net/is-ilani ("stajyer" OR "3. sınıf" OR "yaz stajı") İzmir OR Antalya',
    '"Endüstri Mühendisliği" ("zorunlu yaz stajı" OR "3. sınıf staj" OR "yaz stajyeri") İzmir OR Antalya'
]

# Genel liste sayfalarını ve kapanmış ilanları engelleyen kesin kara listeler
yasakli_url_parcalari = ["/q-", "/jobs?", "search", "is-ilanlari", "staj-ilanlari", "/in/"]
kapali_ilan_ifadeleri = [
    "başvuruları artık kabul etmiyor",
    "artık başvuru kabul etmiyor",
    "başvurular sona ermiştir",
    "yayından kaldırılmıştır",
    "no longer accepting applications",
    "application closed",
    "yıl önce",
    "ay önce"
]

bulunan_ilanlar = []
gorulen_linkler = set()

for sorgu in sorgular:
    # days=30 ile sadece son 1 ayda aktif olan sayfalar çekilir
    sonuc = tavily.search(query=sorgu, search_depth="advanced", max_results=6, days=30)
    for item in sonuc.get("results", []):
        url = item["url"]
        if url in gorulen_linkler:
            continue
        if any(yasak in url.lower() for yasak in yasakli_url_parcalari):
            continue
            
        tam_metin = (item.get("title", "") + " " + item.get("content", "")).lower()
        # Kapanmış veya eski ilan uyarısı varsa doğrudan ele
        if any(kapali in tam_metin for kapali in kapali_ilan_ifadeleri):
            continue
            
        gorulen_linkler.add(url)
        ozet = item["content"][:600]
        bulunan_ilanlar.append(f"Başlık: {item['title']}\nLink: {url}\nÖzet: {ozet}\n---")

ham_veri = "\n".join(bulunan_ilanlar)

# Eğer hiçbir açık ilan kalmadıysa yapay zekayı boşuna yormadan net bilgi ver
if not ham_veri.strip():
    rapor = "📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)\n\nBugün son 30 gün içinde açılmış ve başvuruya açık yeni bir tekil staj ilanı bulunamadı."
else:
    # 4. AJAN 2 & 3: Karar Matrisi ve Minimalist Raporlama (Gemini)
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
Sen uzman bir Endüstri Mühendisliği Kariyer Koçusun. Bugünün tarihi: Kasım 2026.
Aşağıda son 30 gün içinde yayınlanmış güncel web sayfaları ve adayın CV'si yer alıyor.

ADAYIN CV'Sİ:
{cv_metni}

HAM İLAN VERİLERİ:
{ham_veri}

KESİN KURALLAR VE PUANLAMA (100 ÜZERİNDEN):
1. SADECE AÇIK İLANLAR: Başvurusu kapanmış, süresi dolmuş veya "artık başvuru kabul etmiyor" diyen hiçbir ilanı alma.
2. TEKİL İLAN KURALI: Linke tıklandığında doğrudan o şirketin o pozisyonunun ilanı açılmalıdır. Genel liste veya haber sayfalarını ele.
3. UZAKTAN YASAĞI: Tamamen uzaktan (remote/online) olan stajları KESİNLİKLE ELE. Aday fabrika veya kurumsal şirket içinde yerinde staj yapmak istiyor.
4. ŞEHİR KURALI: İstanbul, Ankara, Bursa gibi diğer şehirleri KESİNLİKLE ELE. Sadece **İzmir** veya **Antalya** içindeki yerinde ilanları (veya konumu hiç belirtilmemiş kurumsal programları) al.
5. LOKASYON YAZIMI: İlanda şehir açıkça yazıyorsa şehri/ilçeyi belirt; konum bilgisi hiç geçmiyorsa tam olarak "Konum: İlanda belirtilmemiş" yaz.
6. PUANLAMA MATRİSİ (100 Puan):
   - Konum Uyumu (35 Puan): İzmir veya Antalya içi yerinde (ofis/fabrika) ise 35 puan; konumu belirtilmemişse 15 puan.
   - Staj & Bölüm Uyumu (30 Puan): 3. sınıf öğrencilerine açık, zorunlu yaz stajı, Endüstri Mühendisliği, Üretim/Planlama, Süreç Geliştirme, ERP, Kalite veya Veri Analizi alanındaysa 30 puan.
   - Teknik Yetkinlik Eşleşmesi (35 Puan): CV'deki İleri Excel, Power BI, Python, SQL, İstatistik, AutoCAD/Fusion 360 ve TÜBİTAK/makale projeleriyle örtüşme oranına göre puanla.
7. SIRALAMA: Bulduğun tüm geçerli ilanları en yüksek puandan en düşük puana doğru sırala.

TELEGRAM MESAJ FORMATI (GÖZ YORMAYAN, MİNİMALİST DÜZEN):
- Kesinlikle uzun çizgiler (---), gereksiz yıldız işaretleri (**) veya karmaşık semboller kullanma.
- En başa sadece tek satır başlık at:
  📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)

- Her ilanı tam olarak aşağıdaki sade şablonda alt alta yaz ve ilanlar arasına sadece bir boş satır bırak:

1. [Şirket Adı] - [Pozisyon Adı] ([Puan]/100)
📍 Konum: [Şehir / İlçe veya "İlanda belirtilmemiş"]
🔗 Link: [Başvuru Linki]
💡 CV İpucu: [Öne çıkarılacak 1 proje + 1 anahtar kelimeyi tek cümlede yaz]

Eğer eldeki verilerde gerçekten açık ve kriterlere uyan tekil ilan yoksa sadece "📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)\n\nBugün kriterlere uygun ve başvuruya açık yeni bir tekil staj ilanı bulunamadı." yaz.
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
