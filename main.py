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
    "4400965", "4404937", "4389360", "4386112", "4395663871", "3035554054"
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
        if resp.status_code != 200:
            return False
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
