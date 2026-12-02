🎯 Staj Avcısı Ajan (Otonom Kariyer & İlan Radarı)

Staj Avcısı Ajan, Endüstri Mühendisliği lisans öğrencilerinin zorunlu yaz stajı arayışını otomatize etmek için geliştirilmiş; çok adımlı web tarama, kural tabanlı filtreleme ve yapay zekâ destekli CV eşleştirme mimarisine sahip otonom bir karar destek sistemidir.

---

🚀 Sistem Mimarisi ve Çalışma Mantığı

Proje, "Geniş Ara, Sıkı Ele" (Huni Mantığı) prensibiyle 4 ana katmanda çalışır:

1. Veri Toplama (Tavily Search API): LinkedIn, Kariyer.net, Youthall ve kurumsal kariyer portalları üzerinde hedeflenen lokasyon (İzmir & Antalya) ve bölüm (Endüstri Mühendisliği / Veri Analitiği / Üretim Planlama) odaklı derinlemesine web taraması yapar.
2. Matematiksel ve Statik Eleme (Python Regex & ID Kilidi):
   * İlan URL'lerindeki kronolojik seri numaralarını (ID) denetleyerek geçmiş dönemlere ait ölü ilanları daha LLM katmanına gitmeden eler.
   * Ham HTML ve metin taramasıyla "başvurular sona ermiştir", "artık başvuru kabul etmiyor" veya eski tarihli kayıtları kara listeye alır.
3. Yapay Zekâ Değerlendirme ve Puanlama Motoru (Google Gemini API):
   * Filtreden geçen aktif ilanları adayın özgeçmişiyle (`cv.txt`) karşılaştırır.
   * Sınıf ve Dönem Kilidi: Sadece 3. sınıf ve yaz dönemi zorunlu stajına uygun ilanları tutar; 4. sınıf, yeni mezun veya uzaktan (remote) ilanları eler.
   * 100 Puanlık Karar Matrisi: Lokasyon (35 puan), Bölüm/Staj Uyumu (30 puan) ve Teknik Yetkinlik Örtüşmesi (35 puan) kriterlerine göre ilanları sıralar ve her ilan için kişiselleştirilmiş CV İpucu üretir.
4. Anlık Bildirim ve Otomasyon (GitHub Actions & Telegram Bot API):
   * GitHub Actions cron zamanlayıcısı sayesinde hiçbir yerel sunucuya ihtiyaç duymadan her gün belirlenen saatte bulutta otonom olarak tetiklenir.
   * Üretilen minimalist raporu Telegram Bot API aracılığıyla doğrudan mobil cihaza bildirim olarak iletir.

---

🛠️ Kullanılan Teknolojiler

* Dil: Python 3.x (`requests`, `re`, `os`, `time`)
* Yapay Zekâ & Arama: Google GenAI SDK (`gemini-3.5-flash-lite` / `gemini-3.8-flash`), Tavily Search API
* Otomasyon & CI/CD: GitHub Actions
* Bildirim Entegrasyonu: Telegram Bot API

---

📁 Proje Yapısı

```text
staj-avcisi-ajan/
├── .github/workflows/
│   └── gunluk_tarama.yml   # Günlük otomatik çalışma takvimi (Cron Job)
├── main.py                 # Tarama, filtreleme, puanlama ve Telegram bildirim motoru
├── cv.txt                  # Adayın teknik yetkinlik, proje ve sertifika profili
├── requirements.txt        # Gerekli Python kütüphaneleri
└── README.md               # Proje dokümantasyonu
