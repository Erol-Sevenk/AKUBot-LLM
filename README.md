# AKÜBot

Afyon Kocatepe Üniversitesi Mühendislik Fakültesi öğrencileri için Türkçe soru-cevap asistanı.
Fakülte belgeleri (yönergeler, akademik kadro, müfredatlar, ders programları, staj rehberleri, SKS ve kütüphane belgeleri…) üzerinde **RAG** (belge destekli cevaplama) ile çalışır; cevabın altında dayandığı kaynakları gösterir, belgelerde olmayan sorularda uydurmak yerine öğrenciyi ilgili birime yönlendirir.

![Arayüz](docs/arayuz.png)

> Ayrıntılar: **[RAPOR.md](RAPOR.md)** · RAG tipleri ve model boyutu karşılaştırması: **[docs/AKUBot_Karsilastirma_Raporu.docx](docs/AKUBot_Karsilastirma_Raporu.docx)**

## Sonuçlar (API v5, 15 Aralık 2026)

9 RAG tipi aynı model (Qwen2.5-7B) ve aynı 117 soruyla karşılaştırıldı:

| RAG tipi | Doğru (117) | Ort. süre | Durum |
|---|---|---|---|
| **Hibrit** (vektör + BM25 + Türkçe düzeltmeler + cevap doğrulama) | **%96.6** | **1.5 sn** | varsayılan |
| Adaptive (sayı/yer soruları → Rerank, diğerleri → Hibrit) | %96.6 | 1.7 sn | arayüzde |
| Rerank (bge-reranker-v2-m3 ile yeniden sıralama) | %94.9 | 1.7 sn | arayüzde |
| RAG-Fusion (çoklu sorgu + RRF) | %94.0 | 3.7 sn | arayüzde |
| HyDE | %92.3 | 2.8 sn | sadece karşılaştırma |
| Naive (sadece vektör) | %91.5 | 1.6 sn | sadece karşılaştırma |
| Parent-document | %90.6 | 2.1 sn | sadece karşılaştırma |
| LangChain (EnsembleRetriever, düzeltmesiz) | %90.6 | 1.6 sn | sadece karşılaştırma |
| CRAG (Corrective RAG) | %88.9 | 1.6 sn | arayüzde |

- Testte olmayan 24 yeni soruluk **doğrulama setinde** 5 tip 21–24/24 aldı; tipler arasındaki 1–3 soruluk farklar gürültü içinde. Bu yüzden varsayılan Hibrit.
- **Qwen2.5-14B** doğrulama setinde 7B ile aynı, yönetmelik sorularında biraz daha iyi, ama iki kat yavaş (Hibrit: 1.5 sn → 2.9 sn). Ana model 7B.
- LangChain ile Hibrit arasındaki 6 puanlık fark, Türkçeye ve bu veriye özel eklediğimiz arama ve cevap düzeltmelerinin katkısı.
- Ayrıntılı tablo ve grafikler: `docs/AKUBot_Karsilastirma_Raporu.docx`.

**Doğrulama ve ÖİDB setleri, son sürüm (v5.2), 7B ve 14B:**

| Tip | Doğrulama 7B | Doğrulama 14B | ÖİDB 7B | ÖİDB 14B | Süre 14B |
|---|---|---|---|---|---|
| Hibrit | 22/24 | 23/24 | 23/28 | 26/28 | 2.9 sn |
| Adaptive | 22/24 | 22/24 | 26/28 | 27/28 | 2.9 sn |
| Rerank | 23/24 | 22/24 | 26/28 | 27/28 | 3.0 sn |
| RAG-Fusion | 23/24 | 22/24 | 23/28 | 26/28 | 6.4 sn |
| CRAG | 22/24 | 24/24 | 22/28 | 25/28 | 2.9 sn |

ÖİDB seti, ÖİDB düzeltmeleri yazılırken kullanıldığı için ayarlama setidir; tip seçiminde kanıt sayılmadı. İstemdeki küçük değişiklikler her tipte 3–7 cevabı değiştirdiği için 1–3 soruluk farklar anlamlı sayılmadı.

## Bu sürümde yapılanlar (v4–v5, 12–15 Aralık 2026)

- **Tablolar metne çevrildi:** PDF, XLSX ve resimlerdeki ders programı, müfredat, laboratuvar ve komisyon tabloları cümle haline getirildi (306 parça, 28 belge). Bozuk okunan 289 tablo parçası indeksten çıkarıldı.
- **Halüsinasyon kontrolü:** Cevapta belgede geçmeyen 3+ haneli sayı ya da soyadı varsa o cümle silinir; silinenler API cevabında `silinen_bilgi` alanında döner.
- **Hız:** Model vLLM ile çalışıyor (AWQ 4-bit). Cevap süresi L4'te ≈3.6 sn'den ≈1.5 sn'ye indi.
- **9 RAG tipi** eklendi ve aynı sorularla karşılaştırıldı; arayüzde 5'i kaldı (aşağıda).
- **İndeks temizliği ve güncel kadro:** Güncelliğini yitirmiş 6 belge (638 parça) açılışta indekse alınmıyor; çelişen kişi bilgileri için `guncel_kadro.json` kaydı esas alınıyor. Adında eski yıl geçen ama güncel olan 3 müfredat cezalandırılmıyor.
- **ÖİDB düzeltmeleri:** Öğrenci dili → yönetmelik dili (final → yarıyıl sonu sınavı…), tahmine geçen cevapları reddetme, 28 soruluk ÖİDB test seti.
- **Test setleri:** Zor (24), genel (93), doğrulama (24, önceki testlerde olmayan sorular) ve ÖİDB (28, ayarlama seti).
- **Model boyutu:** `MODEL_BOYUTU` ayarıyla 7B / 14B / 32B; 7B ve 14B karşılaştırıldı.
- **Web arayüzü:** RAG tipi seçici ve "doğrulama şunu çıkardı" notu.

## RAG tipleri nasıl çalışıyor?

Her tip aynı soru hazırlığından geçer (takip sorusu tamamlama, kısaltma açma, eş anlam ekleme) ve aynı modelle cevap üretir. Fark, modele hangi belge parçalarının nasıl seçilip verildiğinde.

| Tip | Ne yapıyor |
|---|---|
| **Hibrit** (varsayılan) | bge-m3 anlam araması (40 aday) + BM25 anahtar kelime araması (40 aday, Türkçe karakter katlama); skor = %70 + %30. Filtreler: sorudaki bölüm dışındaki parçalar elenir, eski belgelere ceza ve "eski" etiketi, kişi sorularında ders programı parçaları elenir, aynı dosyadan en fazla 2 parça. En iyi 6 parça modele verilir; benzerlik 0.35 altındaysa ret. Cevap sonrası isim düzeltme, temizlik ve doğrulama |
| **Adaptive** | Soruda "kaç, ne kadar, nerede, dahili, oda, ofis, numara, derslik" geçiyorsa Rerank yolu, diğer sorular Hibrit yolu |
| **Rerank** | Hibrit aramanın 30 adayı `bge-reranker-v2-m3` (cross-encoder) ile soru–parça çifti birlikte okunarak yeniden sıralanır; en iyi 6 parça |
| **RAG-Fusion** | Model soruyu 3 farklı biçimde yazar (bölüm adı korunur); 4 sorgunun Hibrit sonuçları Reciprocal Rank Fusion ile birleşir |
| **CRAG** | Hibrit arama; model her parçayı "gerekli mi" diye işaretler. İlgili parça yoksa soruyu yeniden yazıp tekrar arar, yine yoksa reddeder |
| Naive | Sadece anlam araması, ilk 6 parça; filtre ve düzeltme yok (karşılaştırma için) |
| HyDE | Model önce tahmini bir cevap yazar; anlam araması soru + tahmini cevapla, anahtar kelime araması orijinal soruyla (karşılaştırma için) |
| Parent-document | Soru-cevap kayıtlarına 3 yer; kalan yerlere belge parçaları önceki/sonraki parçalarıyla birleştirilerek konur (karşılaştırma için) |
| LangChain | LangChain FAISS + BM25Retriever → EnsembleRetriever (0.7/0.3) → ChatPromptTemplate → aynı Qwen. Takip tamamlama ve kısaltma açma var; filtreler, isim düzeltme, temizlik ve doğrulama yok (karşılaştırma için) |

## Mimari

```
Tarayıcı ──► ASP.NET Core (web/AkubotWeb) ──HTTPS + X-API-Key──► FastAPI (Colab, L4/T4 GPU) ──► RAG
  sohbet arayüzü     /api/chat                    Cloudflare tüneli          /sor               ├─ bge-m3 + FAISS (vektör)
  + RAG tipi seçici                                                                             ├─ BM25 (anahtar kelime)
                                                                                                ├─ bge-reranker-v2-m3 (Rerank/Adaptive)
                                                                                                └─ Qwen2.5-7B-Instruct-AWQ (vLLM)
```

| Bileşen | Ayrıntı |
|---|---|
| Model | Qwen2.5-7B-Instruct, AWQ 4-bit, **vLLM** ile (vLLM açılamazsa transformers + NF4'e döner). `MODEL_BOYUTU = "14b"` / `"32b"` ile büyük model denenebilir (L4 gerekir) |
| Embedding | `BAAI/bge-m3`, FAISS `IndexFlatIP` |
| İndeks | Belgeler + soru-cevap kayıtları + özet kayıtları + **tablo metinleri** (PDF/resim tablolarından üretilen 306 cümle). Güncelliğini yitirmiş 6 belge açılışta indekse alınmaz; `guncel_kadro.json` kaydı eklenir |
| Arama | Hibrit: %70 vektör + %30 BM25 · Türkçe karakter katlama · bölüm filtresi · eski belgelere skor cezası · aynı dosyadan en fazla 2 parça |
| Soru işleme | Kısaltma açma (İME, ÇAP, GANO…) · takip sorusu tamamlama · öğrenci dili → yönetmelik dili (final → yarıyıl sonu sınavı…) |
| Cevap sonrası | İsim düzeltme · **cevap doğrulama** (belgede geçmeyen 3+ haneli sayı ya da soyadı içeren cümle silinir) · tahmine geçen cevabı reddetme |
| Servis | FastAPI + Cloudflare quick tunnel (Colab'de) |
| Web | ASP.NET Core 8, tek sayfa sohbet arayüzü (`wwwroot/index.html`), RAG tipi seçici |

## Klasörler

| Dosya | İçerik |
|---|---|
| `notebooks/AKUBot_API_v5.ipynb` | **Servisin son hali – bunu çalıştır.** 9 RAG tipi (arayüzde 5), vLLM, tablo metinleri, indeks temizliği, ÖİDB düzeltmeleri; 4 soru setiyle karşılaştırma (10. bölüm) |
| `notebooks/AKUBot_API_v3.ipynb`, `AKUBot_API_v2.ipynb` | Daha eski servisler (yedek) |
| `notebooks/AKUBot_RAG_v5.ipynb` | RAG indeksini kurma + 34 soruluk karşılaştırmalı test |
| `notebooks/AKUBot_RAG_v6.ipynb` … `v8.ipynb` | 93 soruluk test, reranker denemesi, madde bazlı parçalama denemesi |
| `notebooks/AKUBot_Egitim_v2.ipynb` | QLoRA ince ayar eğitimi |
| `araclar/tablo_donusturme/` | PDF/XLSX/resim tablolarını cümleye çeviren betikler (`hepsi.py` → `tablo_metinleri.json`) |
| `araclar/veri_celiski_taramasi.py` | İndekste aynı görev için farklı kişi / aynı kişi için farklı oda geçen yerleri listeler (Colab'de, modelsiz) |
| `web/AkubotWeb/` | ASP.NET Core uygulaması + sohbet arayüzü |
| `docs/` | Raporlar ve arayüz ekran görüntüsü |

Veri ve büyük dosyalar (soru-cevap JSON'ları, PDF/DOCX belgeler, `tablo_metinleri.json`, LoRA modeli, FAISS indeksi) GitHub'da değil, ortak Google Drive klasörü **AKUbot-LLM** içindedir.

## Nasıl çalıştırılır?

### Ön koşullar
- Google Drive'daki **AKUbot-LLM** klasörüne erişim. Klasör sana paylaşıldıysa Drive'ım'a kısayol olarak ekle (sağ tık → **Kısayol ekle** → Drive'ım). Notebook'lar `/content/drive/MyDrive/AKUbot-LLM/...` yolunu kullanır; kısayolun adı tam olarak `AKUbot-LLM` olmalı.
- Klasörde `RAG_Indeks/` (FAISS indeksi) ve `4_Kodlar/tablo_metinleri.json` bulunmalı.
- Bilgisayarda **.NET 8 SDK** (`dotnet --version` → 8.x).

### 1. Yapay zeka servisini başlat (Colab)
1. `notebooks/AKUBot_API_v5.ipynb` dosyasını Colab'de aç (Drive'daki `4_Kodlar/AKUBot_API_v5.ipynb` kopyasına çift tıkla ya da Dosya → Not defteri yükle).
2. **Çalışma zamanı → Çalışma zamanı türünü değiştir → L4 GPU** (7B için T4 de yeter).
3. **Çalışma zamanı → Tümünü çalıştır.** Drive izni sorulursa onayla. İlk açılış ≈10-15 dk (vLLM kurulumu, model ve reranker indirilir). İlk hücredeki pip "dependency conflicts" uyarıları sorun değildir.
4. **"7. Servisi başlat"** hücresi şunları yazdırır, bir sonraki adımda lazım:
   ```
   GENEL ADRES : https://xxxx-xxxx.trycloudflare.com
   API ANAHTARI: ...
   ```
5. **"8. Uçtan uca test"** hücresi örnek soruları tünel üzerinden sorar. Tünel cevap vermiyorsa kendisi atlar; **çalışan hücreyi ■ ile durdurma** (vLLM motorunu da kapatabiliyor).
6. "10. RAG tiplerinin karşılaştırması" isteğe bağlıdır (5 tip ≈30-35 dk, L4); sonuçlar Drive'da `Test_Sonuclari/` klasörüne kaydedilir.

> Servis, Colab sekmesi açık kaldığı sürece çalışır. Colab yeniden başlarsa **adres ve anahtar değişir**; web uygulamasındaki ayarı da güncelle. Tünel adresi alınamazsa 7. bölümdeki yedek tünel hücresini çalıştır.

### 2. Web uygulamasını çalıştır
```bash
cd web/AkubotWeb
cp appsettings.Local.ornek.json appsettings.Local.json      # Windows: copy appsettings.Local.ornek.json appsettings.Local.json
```
`appsettings.Local.json` içine Colab'in verdiği adresi ve anahtarı yaz:
```json
{ "Akubot": { "BaseUrl": "https://xxxx-xxxx.trycloudflare.com", "ApiKey": "..." } }
```
sonra:
```bash
dotnet run
```
Tarayıcıda **http://localhost:5098** adresini aç. Sağ üstte **Çevrimiçi** yazıyorsa bağlantı tamam. Sağ üstteki seçiciden RAG tipi değiştirilebilir (varsayılan: Hibrit).

> `appsettings.Local.json` git'e gönderilmez (`.gitignore`); API anahtarını repoya yazma.

### 3. Belge ya da soru-cevap eklemek
1. Yeni PDF/DOCX/XLSX/TXT ya da JSON dosyasını Drive'daki `AKUbot-LLM/2_VeriSeri_Paylaşımı/` altında ilgili bölüm klasörüne koy (bölüm, klasör adından anlaşılır).
2. `AKUBot_RAG_v5.ipynb`'yi `INDEKSI_YENIDEN_KUR = True` ile çalıştırıp indeksi yeniden kur.
3. Belgede tablo varsa `araclar/tablo_donusturme/hepsi.py` ile `tablo_metinleri.json`'u yeniden üret ve Drive'daki `4_Kodlar/` klasörüne koy.
4. `AKUBot_API_v5.ipynb`'yi baştan çalıştır, sonra 10. bölümdeki karşılaştırmayı çalıştırıp skorun düşmediğini kontrol et.

Kişi bilgisi belgeler arasında çelişiyorsa doğrusunu `AKUBot_API_v5.ipynb` → "6c-2" hücresindeki `KADRO_KAYITLARI` listesine ekle.

## API

`POST /sor` (FastAPI) — başlıkta `X-API-Key` zorunlu

```jsonc
// istek
{ "soru": "telefonu ne?",
  "rag_tipi": "hibrit",          // isteğe bağlı: hibrit, adaptive, rerank, fusion, crag (ve naive, parent, langchain, hyde)
  "gecmis": [ { "rol": "kullanici", "metin": "Elektrik Mühendisliği bölüm başkanı kim?" },
              { "rol": "asistan",   "metin": "Bölüm Başkanı Prof. Dr. Fatih Onur HOCAOĞLU'dur." } ] }
// cevap
{ "cevap": "...", "reddedildi": false, "sure_ms": 1500, "rag_tipi": "hibrit",
  "anlasilan_soru": "Elektrik Mühendisliği bölüm başkanı Prof. Dr. Fatih Onur HOCAOĞLU'nun telefon numarası nedir?",
  "silinen_bilgi": [],           // doğrulamanın belgede bulamayıp sildiği sayı/isimler
  "kaynaklar": [ { "bolum": "Elektrik Mühendisliği", "dosya": "eemsoru.json", "etiket": "Soru-Cevap kaydı", "skor": 0.8 } ] }
```
ASP.NET tarafı aynı gövdeyi `POST /api/chat` ile alır ve servise iletir. `GET /saglik` servisin ayakta olup olmadığını, `GET /rag_tipleri` kullanılabilir RAG tiplerini döndürür.

## Bilinen sınırlamalar
- Servis Colab'e bağlı: kalıcı değil, oturum kapanınca adres değişir.
- Cevap doğrulama sadece sayı ve soyadlarına bakar; sayı ya da isim içermeyen uydurma bir cümleyi yakalamaz.
- Taranmış (resim) müfredatlar (İnşaat ve Harita 2024, Maden 2021) henüz metne çevrilmedi.
- Bazı belgelerde kişi bilgisi çelişiyor (ör. Biyomedikal bölüm başkanı); `araclar/veri_celiski_taramasi.py` ile listelenip `guncel_kadro` kaydıyla düzeltiliyor.
- KYK, burs, yurt, günlük yemek menüsü ve diğer fakülteler için belge yok; bu sorular reddedilir.
