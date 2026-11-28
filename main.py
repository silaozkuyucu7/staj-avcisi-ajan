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

# 3. AJAN 1: İlan Avcısı (Geniş Ağ: Kurumsal Programlar + Tekil İlanlar)
tavily = TavilyClient(api_key=TAVILY_API_KEY)
sorgular = [
    'site:tr.linkedin.com/jobs/view ("staj" OR "intern" OR "3. sınıf" OR "trainee") İzmir',
    'site:tr.linkedin.com/jobs/view ("staj" OR "intern" OR "3. sınıf" OR "trainee") Antalya',
    'site:youthall.com ("staj" OR "3. sınıf" OR "zorunlu staj" OR "yetiştirme programı") İzmir OR Antalya',
    'site:kariyer.net/is-ilani ("stajyer" OR "3. sınıf" OR "yaz stajı" OR "üniversite stajyeri" OR "yetiştirme programı") İzmir OR Antalya',
    '"Endüstri Mühendisliği" ("zorunlu yaz stajı" OR "3. sınıf staj" OR "yaz stajyeri" OR "staj programı") İzmir OR Antalya'
]

yasakli_url_parcalari = [
    "/q-", "/jobs?", "search", "is-ilanlari", "staj-ilanlari", "/in/",
    "4400965", "4404937", "4389360", "4386112", "4395663871", "3035554054",
    "4464900", "4399538"
]

kapali_ilan_ifadeleri = [
    "başvuruları artık kabul etmiyor",
    "artık başvuru kabul etmiyor",
    "başvurular sona ermiştir",
    "yayından kaldırılmıştır",
    "no longer accepting applications",
    "application closed",
    "bu ilan yayında değil"
]

def ilan_gercekten_acik_mi(url):
    """Linke bizzat bağlanıp sayfanın canlı HTML içeriğinde kapalı uyarısı olup olmadığını denetler."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=8)
        # Site bot koruması (403 vb.) verirse ilanı çöpe atma, Gemini incelesin
        if resp.status_code != 200:
            return True
        canli_html = resp.text.lower()
        if any(ifade in canli_html for ifade in kapali_ilan_ifadeleri):
            return False
        return True
    except Exception:
        return True

bulunan_ilanlar = []
gorulen_linkler = set()

for sorgu in sorgular:
    sonuc = tavily.search(query=sorgu, search_depth="advanced", max_results=6, days=30)
    for item in sonuc.get("results", []):
        url = item["url"]
        if url in gorulen_linkler:
            continue
        if any(yasak in url.lower() for yasak in yasakli_url_parcalari):
            continue
            
        tam_metin = (item.get("title", "") + " " + item.get("content", "")).lower()
        if any(kapali in tam_metin for kapali in kapali_ilan_ifadeleri):
            continue

        if not ilan_gercekten_acik_mi(url):
            print(f"Kapalı ilan elendi: {url}")
            continue
            
        gorulen_linkler.add(url)
        ozet = item["content"][:650]
        bulunan_ilanlar.append(f"Başlık: {item['title']}\nLink: {url}\nÖzet: {ozet}\n---")

ham_veri = "\n".join(bulunan_ilanlar)

if not ham_veri.strip():
    rapor = "📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)\n\nBugün kriterlere uygun ve başvuruya açık yeni bir tekil staj ilanı bulunamadı."
else:
    # 4. AJAN 2 & 3: Sıkı Elek, Karar Matrisi ve Minimalist Raporlama (Gemini)
    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
Sen uzman bir Endüstri Mühendisliği Kariyer Koçusun. Bugünün tarihi: Kasım 2026.
Aşağıda canlı sayfa kontrolünden geçmiş güncel ilan verileri ve adayın CV'si yer alıyor.

ADAYIN CV'Sİ:
{cv_metni}

HAM İLAN VERİLERİ:
{ham_veri}

KESİN ELEME VE PUANLAMA KURALLARI (SIKI ELEK):
1. SINIF VE DÖNEM KİLİDİ (ÇOK ÖNEMLİ): Aday şu an 3. sınıf öğrencisidir ve 2027 yaz dönemi için zorunlu yaz stajı aramaktadır.
   - İlanda "Sadece 4. sınıf", "Mezuniyet aşamasında", "Yeni mezun" şartı varsa KESİNLİKLE ELE.
   - İlanda "Dönem içi uzun dönem staj", "Haftada en az 3/4 gün okul döneminde devam zorunluluğu" gibi yaz stajına uymayan şartlar varsa KESİNLİKLE ELE.
   - Sadece 3. sınıfların başvurabildiği ve yaz stajı / zorunlu staj kapsamında değerlendirilebilen ilanları veya kurumsal öğrenci yetiştirme programlarını tut.
2. SADECE AÇIK İLANLAR: Başvurusu kapanmış veya süresi dolmuş hiçbir ilanı alma.
3. TEKİL İLAN KURALI: Linke tıklandığında doğrudan o şirketin o pozisyonunun ilanı açılmalıdır. Genel liste veya haber sayfalarını ele.
4. UZAKTAN YASAĞI: Tamamen uzaktan (remote/online) olan stajları KESİNLİKLE ELE. Aday fabrika veya kurumsal şirket içinde yerinde staj yapmak istiyor.
5. ŞEHİR KURALI: İstanbul, Ankara, Bursa gibi diğer şehirleri KESİNLİKLE ELE. Sadece **İzmir** veya **Antalya** içindeki yerinde ilanları (veya konumu belirtilmemiş ulusal/kurumsal programları) al.
6. LOKASYON YAZIMI: İlanda şehir açıkça yazıyorsa şehri/ilçeyi belirt; konum bilgisi hiç geçmiyorsa tam olarak "Konum: İlanda belirtilmemiş" yaz.
7. PUANLAMA MATRİSİ (100 Puan):
   - Konum Uyumu (35 Puan): İzmir veya Antalya içi yerinde (ofis/fabrika) ise 35 puan; konumu belirtilmemişse 15 puan.
   - Staj & Bölüm Uyumu (30 Puan): 3. sınıf zorunlu yaz stajına uygun, Endüstri Mühendisliği, Üretim/Planlama, Süreç Geliştirme, ERP, Kalite veya Veri Analizi alanındaysa 30 puan.
   - Teknik Yetkinlik Eşleşmesi (35 Puan): CV'deki İleri Excel, Power BI, Python, SQL, İstatistik, AutoCAD/Fusion 360 ve TÜBİTAK/makale projeleriyle örtüşme oranına göre puanla.
8. SIRALAMA: Bulduğun tüm geçerli ilanları en yüksek puandan en düşük puana doğru sırala.

TELEGRAM MESAJ FORMATI (GÖZ YORMAYAN, MİNİMALİST DÜZEN):
- Kesinlikle uzun çizgiler (---), gereksiz yıldız işaretleri (**) veya karmaşık semboller kullanma.
- En başa sadece tek satır başlık at:
  📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)

- Her ilanı tam olarak aşağıdaki sade şablonda alt alta yaz ve ilanlar arasına sadece bir boş satır bırak:

1. [Şirket Adı] - [Pozisyon Adı] ([Puan]/100)
📍 Konum: [Şehir / İlçe veya "İlanda belirtilmemiş"]
🔗 Link: [Başvuru Linki]
💡 CV İpucu: [Öne çıkarılacak 1 proje + 1 anahtar kelimeyi tek cümlede yaz]

Eğer sıkı elekten geçen gerçekten açık bir ilan kalmadıysa sadece "📋 ZORUNLU YAZ STAJI RADARI (İZMİR & ANTALYA)\n\nBugün 3. sınıf zorunlu yaz stajı kriterlerine uygun ve başvuruya açık yeni bir tekil ilan bulunamadı." yaz.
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

# 5. AJAN 4: Telegram Bildirim Sorumlusu (Yanıt Doğrulamalı)
print("Üretilen Rapor Özeti:\n", rapor)
telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
for i in range(0, len(rapor), 4000):
    tg_yanit = requests.post(telegram_url, data={
        "chat_id": TELEGRAM_CHAT_ID,
        "text": rapor[i:i+4000]
    })
