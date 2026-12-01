# AKÜBot – Proje Durum Raporu

*Afyon Kocatepe Üniversitesi Mühendislik Fakültesi soru-cevap asistanı · Son güncelleme: 1 Aralık 2026*

## 1. Özet

AKÜBot, fakülte belgelerine dayanarak öğrenci sorularını Türkçe cevaplayan bir sohbet asistanıdır. Proje **yalnızca ince ayar (fine-tuning)** yaklaşımıyla başladı. Bu yaklaşım kesin bilgileri (isim, oda numarası, tarih) öğretemediği için **RAG (belge destekli cevaplama)** mimarisine geçildi.

| | Başlangıç | Şu an |
|---|---|---|
| Yöntem | Qwen2.5-7B + QLoRA ince ayar | Hibrit RAG (bge-m3 + BM25 + FAISS) + Qwen2.5-7B |
| Doğruluk (34 soruluk test) | **%26** | **%97** |
| Bölüm karışması | Sık (ör. Jeoloji başkanını Elektrik'e yazma) | Testte görülmedi |
| Kullanım | Sadece Colab hücresi | Web arayüzü + ASP.NET + FastAPI servisi |

Uçtan uca çalışan bir sistem var. En büyük eksik, servisin **Colab'e bağlı olması**: kalıcı değil. Ayrıca son canlı kullanım düzeltmeleri henüz test setiyle ölçülmedi (bkz. Bölüm 5).

---

## 2. Mimari

```
Tarayıcı ──► ASP.NET Core 8 ──HTTPS + X-API-Key──► FastAPI (Colab T4 GPU)
 (wwwroot/index.html)  /api/chat      Cloudflare tüneli      /sor
                                                              │
                         ┌────────────────────────────────────┤
                         ▼                                    ▼
              Soru işleme                               Cevap üretimi
              • kısaltma açma (İME, ÇAP…)               • Qwen2.5-7B-Instruct (4-bit)
              • takip sorusu tamamlama                  • belge tarihleri ve kurallarla prompt
              Hibrit arama                              • Latin dışı alfabe filtresi
              • bge-m3 + FAISS (%70) + BM25 (%30)
              • bölüm filtresi, eski belge cezası
              • aynı dosyadan en fazla 2 parça
```

**Bilgi kaynağı:** Ortak Drive klasörü `AKUbot-LLM` → 16 soru-cevap JSON dosyası (695 kayıt) + bölüm klasörlerindeki PDF/DOCX/XLSX/TXT/görseller → **5262 parçalık** FAISS indeksi.

---

## 3. Yapılanlar

### 3.1 Veri temizliği
İlk eğitimde model bölümleri karıştırıyordu. Veri incelendiğinde sebepler bulundu ve düzeltildi:

| Sorun | Düzeltme |
|---|---|
| Bölüm dosyalarındaki **soruların çoğunda bölüm adı yoktu** ("Birinci sınıfların danışmanı kimdir?") | **276 soru** kendi bölüm adıyla yeniden yazıldı, 23 cevaptaki "bölümümüz" ifadeleri bölüm adıyla değiştirildi |
| Aynı soru farklı dosyalarda farklı cevaplarla geçiyordu (ör. "Staj komisyonu başkanı") | 4 çelişki giderildi (fakülte/bölüm komisyonu ayrıldı) |
| **Bölüm başkanı bilgileri dosyalar arasında çelişkiliydi**. İnşaat başkanı olarak Dekan yazıyordu | İnşaat (GÖRHAN), Maden (ENGİN), Bilgisayar (KARASEKRETER), Biyomedikal (ÖZCAN) JSON'larda ve ham belgelerde (`fakülte kurulu.txt`, `akademik kadro.txt`) düzeltildi |

Orijinaller `_yedek_orijinal` klasöründe saklandı. Değişiklik listesi: `_degisiklik_raporu.csv`.

### 3.2 İnce ayar (QLoRA) – `AKUBot_Egitim_v2.ipynb`
- v1'deki hata düzeltildi: loss tüm metne (soru + system prompt) uygulanıyordu, artık **sadece cevaba** uygulanıyor.
- Eval seti her epoch ölçülüyor, en iyi checkpoint otomatik seçiliyor (eval loss: 1.23 → **1.18** → 1.28; 2. epoch seçildi, 3. epoch'ta ezberleme başladı).
- **Sonuç:** Model üslubu ve reddetme davranışını öğrendi ama kesin bilgileri öğrenemedi. Eğitim verisinde bulunan sorularda bile isim uydurdu. **Bu bulgu RAG'e geçiş kararının dayanağıdır.**

### 3.3 RAG – `AKUBot_RAG_v5.ipynb`
Beş sürümde geliştirildi. Her sürüm bir önceki testte bulunan hatayı hedefledi:

| Sürüm | Eklenen | Çözülen sorun |
|---|---|---|
| v1 | bge-m3 + FAISS, bölüm filtresi, benzerlik eşiği | Bölüm karışması |
| v2 | Türkçe OCR (taranmış PDF, görsel), `.doc` desteği, 34 soruluk test seti | 25 dosya okunamıyordu; `..txt` adlı dosyalar atlanıyordu |
| v3 | Hibrit arama (BM25), "üçüncü" → "3." normalleştirme, eski belgelere skor cezası | 2018 tarihli rehberdeki eski danışman bilgisinin seçilmesi |
| v4 | İçerik bazlı bölüm filtresi | "Genel" etiketli dosyalardan başka bölüm bilgisinin sızması |
| v5 | Unicode (NFD/NFC) düzeltmesi, Latin dışı alfabe filtresi | Drive'daki "inşaat müh" klasörü tanınmıyordu (430 parça yanlış etiketliydi); cevaplarda Rusça/Çince kayma |

**v5 sonuçları (34 soru):**

| Kategori | Sadece LoRA | Qwen + RAG | LoRA + RAG |
|---|---|---|---|
| Kişi / görev | 1/15 | 14/15 | 15/15 |
| Sadece ham belgede olan bilgi | 0/2 | 2/2 | 2/2 |
| İletişim (oda, dahili) | 0/2 | 2/2 | 2/2 |
| Sayı / kural | 4/10 | 10/10 | 10/10 |
| Çapraz bölüm | 1/1 | 1/1 | 0/1 |
| Tuzak (reddetmeli) | 3/4 | 4/4 | 4/4 |
| **Toplam** | **9/34 (%26)** | **33/34 (%97)** | **33/34 (%97)** |

Son dört çalıştırmada Qwen + RAG 31/32/33/32, LoRA + RAG 33/33/33/31 aldı. İkisi istatistiksel olarak eşit. **Servis varsayılan olarak Qwen + RAG kullanır**, çünkü LoRA'lı model doğru bilgi bağlamda yazarken bile ezberinden farklı cevap verebildi (ör. oda 1226 yerine "124", "Evet" yerine "Hayır").

### 3.4 Servis – `AKUBot_API.ipynb`
- FastAPI: `GET /saglik`, `POST /sor`, `GET /docs` (Swagger).
- `X-API-Key` ile koruma. GPU kilidiyle eşzamanlı istekler sıraya alınıyor.
- Cloudflare quick tunnel ile herkese açık HTTPS adresi.

### 3.5 Web uygulaması – `web/AkubotWeb`
- ASP.NET Core 8, ek NuGet paketi yok. Typed `HttpClient`, zaman aşımı ve hata yönetimi var (servis kapalıysa 503 + anlaşılır mesaj).
- Tek sayfa sohbet arayüzü: örnek sorular, kaynak listesi (eski belgeler kırmızı etiketli), reddedilen sorular için ayrı kutu, servis durum göstergesi, "Yeni sohbet" düğmesi, mobil uyum.
- Kişiye özel ayarlar `appsettings.Local.json` dosyasında. Bu dosya git'e gönderilmez.

### 3.6 Canlı kullanımda bulunup düzeltilenler
Kontrollü testte görünmeyen ama gerçek kullanımda çıkan sorunlar:

| Belirti | Sebep | Düzeltme |
|---|---|---|
| "İME hakkında bilgi" sorusuna itirazdan başlayan, kopuk cevap | Dar kapsamlı soru-cevap kayıtları bağlamı dolduruyordu | Aynı dosyadan en fazla 2 parça; genel sorularda "önce tanım, sonra süreç" kuralı |
| "İME" → "İletişim ve Mesleki Eğitim" uydurması | Yönergede "İME" kısaltması hiç geçmiyor (146 kez açık hali var) | Kısaltma sözlüğü: İME, ÇAP, GANO, OBS, ÖİD, SKS, UZEM, KYK |
| Önceki soruyu hatırlamama ("telefonu ne?") | Her soru bağımsız gönderiliyordu | Sohbet geçmişi + takip sorusunu tek başına anlaşılır hale getirme ("Anlaşılan soru" arayüzde gösteriliyor) |
| Yeni konuya eski konunun karışması ("kyk" → önceki hocanın adı) | Her soru tamamlanmaya çalışılıyordu | Sadece kısa (≤4 kelime) ya da gönderme kelimesi ("peki", "onun", "bu"…) içeren sorular tamamlanıyor |
| "kerem gencer kimdir" → reddedildi | Kısa isim sorusunda vektör skoru eşiğin (0.50) altındaydı | Eşik 0.35'e indi |
| "odası nerede" → reddedildi | Belgede "ofis" yazıyor, model eşleştirmedi | Eş anlamlılar (oda = ofis, hoca = öğretim üyesi) ve kişi sorusu kuralı |

---

## 4. Dosya haritası

| Yol | İçerik |
|---|---|
| `notebooks/AKUBot_API.ipynb` | Servisi çalıştıran notebook (tüm canlı düzeltmeler dahil) |
| `notebooks/AKUBot_RAG_v5.ipynb` | İndeks kurma + 34 soruluk karşılaştırma |
| `notebooks/AKUBot_Egitim_v2.ipynb` | QLoRA eğitimi |
| `web/AkubotWeb/` | ASP.NET Core uygulaması ve arayüz |
| Drive: `AKUbot-LLM/` | Düzeltilmiş soru-cevap JSON'ları (`2_VeriSeri_Paylaşımı`), ham belgeler, LoRA modeli (`AKUBot_LoRA_Model_v2`), FAISS indeksi (`RAG_Indeks`) |

Kurulum adımları için `README.md`'ye bakın.

---

## 5. Eksikler ve yapılacaklar

### Öncelik 1 – Teslim öncesi mutlaka
1. **Son düzeltmeler test setiyle ölçülmedi.** Eşik 0.35, eş anlamlı ve kişi kuralı, kısaltma açma, kaynak çeşitliliği ve takip sorusu tamamlama `AKUBot_API.ipynb`'de var ama `AKUBot_RAG_v5.ipynb`'nin 34 soruluk testinde yok. Aynı ayarlarla test yeniden çalıştırılıp %97'nin korunduğu (özellikle tuzak soruların hâlâ reddedildiği) doğrulanmalı.
2. **Test seti canlı kullanımı yansıtmıyor.** Mevcut 34 soru düzgün ve tam yazılmış. Küçük harfli, kısaltmalı ve takip sorularından oluşan 15-20 soru eklenmeli (ör. "ime nedir", "odası nerede", "kyk ne zaman"). Hedef en az 50 soru.
3. **Kalıcı barındırma yok.** Servis Colab sekmesi açıkken çalışıyor; ücretsiz oturum birkaç saatte kapanıyor, her açılışta adres ve anahtar değişiyor. Sunum için yeterli; kalıcı kullanım için GPU'lu bir sunucu (bölüm sunucusu, Hugging Face Spaces/Inference Endpoints vb.) ve sabit adres gerekir.

### Öncelik 2 – Kalite
4. **Drive'daki verinin tamamı incelenmedi.** Yerel klasörde 695 kayıt varken Drive'da 1371 kayıt okunuyor. Aradaki dosyalar (`ÖİD*.json`, yönetmelikler vb.) kontrol edilmedi; çelişki taraması da onları kapsamıyor. "Genel" etiketli 1259 parça var.
5. **Eski belgeler hâlâ indekste.** `BM_ORYANTASYON_2024`, `ELEKTRİK-...-REHBERİ_2018-2019` gibi belgeler skor cezasıyla geri plana itiliyor ama silinmedi. Belgelerin güncellik takibi elle yapılıyor.
6. **OCR tablo yapısını bozuyor.** Görsel olarak saklanan laboratuvar listeleri ve danışman kurulu tablolarında isim-yıl eşleşmesi kayboluyor. Önemli tablolar elle `.txt`'ye aktarılmalı.
7. **Kısa yeni konular** (≤4 kelime, ör. "staj kaç gün") takip sorusu sanılabiliyor. "Anlaşılan soru" satırıyla izlenmeli.
8. **Kapsam dışı konular:** KYK, burs, yurt gibi sık sorulabilecek konularda belge yok; bot doğru şekilde reddediyor ama kapsam genişletilebilir.
9. **Değerlendirme kaba:** Doğruluk, cevapta anahtar kelime geçip geçmediğine bakıyor. Cevabın tamamının doğruluğu ve kaynak isabeti ayrıca ölçülmüyor.

### Öncelik 3 – Ürünleşme
10. **Hız:** Cevaplar 5-20 sn sürüyor (T4); takip sorularında +1-2 sn. Akışlı (streaming) cevap yok; GPU tek istek işlediği için eşzamanlı kullanıcılar sırada bekliyor.
11. **Güvenlik:** Tek bir API anahtarı var; istek sınırlama (rate limit), kullanıcı kimlik doğrulaması ve kayıt (log) yok. Swagger herkese açık.
12. **Arayüz:** Sayfa yenilenince sohbet geçmişi kayboluyor; cevaplar için geri bildirim (👍/👎) yok; üniversite logosu eklenmedi.
13. **LoRA modeli üretimde kullanılmıyor.** Bağlamı göz ardı etme eğilimi var. İleride "bağlam + soru → cevap" formatında (RAFT tarzı) yeniden eğitilirse hem üslup hem doğruluk birlikte sağlanabilir.
14. **Belge güncelleme süreci elle:** Yeni belge eklenince indeks baştan kuruluyor (OCR yüzünden 10-20 dk). Artımlı güncelleme yok.
15. **Otomatik test / CI yok.** Kod değişikliklerinin sonucu elle notebook çalıştırılarak kontrol ediliyor.

---

## 6. Raporda kullanılabilecek bulgular
- **İnce ayar bilgi öğretmez, üslup öğretir.** Aynı model ve veriyle LoRA %26, RAG %97.
- **Verideki bağlam eksikliği model hatasına dönüşür.** Bölüm adı içermeyen sorular, modelin bölümleri karıştırmasının ana sebebiydi.
- **Kontrollü test ile canlı kullanım farklıdır.** %97 başarılı sistem, kısaltma, takip sorusu ve eş anlamlı kelime kullanan gerçek sorularda yeni hatalar gösterdi (Bölüm 3.6).
- **Küçük teknik ayrıntılar büyük etki yapar.** Unicode biçimi (NFD) yüzünden bir bölümün 430 belge parçası yanlış etiketlenmişti; `repetition_penalty` gibi tek bir üretim ayarı ise isimlerin bozulmasına yol açabiliyordu.
