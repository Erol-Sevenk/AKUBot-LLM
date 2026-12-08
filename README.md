# AKÜBot

Afyon Kocatepe Üniversitesi Mühendislik Fakültesi öğrencileri için Türkçe soru-cevap asistanı.
Fakülte belgeleri (yönergeler, akademik kadro, müfredatlar, staj rehberleri, SKS ve kütüphane belgeleri…) üzerinde **RAG** (belge destekli cevaplama) ile çalışır; cevabın altında dayandığı kaynakları gösterir, belgelerde olmayan sorularda uydurmak yerine öğrenciyi ilgili birime yönlendirir.

![Arayüz](docs/arayuz.png)

> Yapılanların ayrıntısı, test sonuçları ve eksikler için: **[RAPOR.md](RAPOR.md)**

## Sonuçlar (API v3, 8 Aralık 2026)

| Test | Soru | Doğru |
|---|---|---|
| İlk test (düzgün yazılmış sorular) | 34 | 34 (%100) |
| Genel test (gerçekçi yazım, takip ve tuzak sorular dahil) | 93 | 92 (%99) |
| Zor test (cevabı sadece PDF/Word belgesinde geçen) | 24 | 21 (%88) |

Başlangıçta yalnızca ince ayarlı model (QLoRA) %26 doğruluktaydı: üslubu öğrendi ama isim, oda, tarih uydurdu. Belgeleri her soruda modele veren hibrit RAG'e geçilince doğruluk %97'ye, sonraki düzeltmelerle %99'a çıktı.

## Mimari

```
Tarayıcı ──► ASP.NET Core (web/AkubotWeb) ──HTTPS + X-API-Key──► FastAPI (Colab, T4 GPU) ──► RAG
  sohbet arayüzü     /api/chat                    Cloudflare tüneli          /sor          ├─ bge-m3 + FAISS (vektör)
                                                                                           ├─ BM25 (anahtar kelime)
                                                                                           └─ Qwen2.5-7B-Instruct (4-bit)
```

| Bileşen | Ayrıntı |
|---|---|
| Model | Qwen2.5-7B-Instruct, 4-bit NF4 (QLoRA ile eğitilmiş LoRA adaptörü de var, varsayılan olarak kapalı) |
| Embedding | `BAAI/bge-m3`, FAISS `IndexFlatIP` (5264 parça: belgeler + soru-cevap kayıtları + özet kayıtları) |
| Arama | Hibrit: %70 vektör + %30 BM25 · Türkçe karakter katlama (`bolum` = `bölüm`) · bölüm filtresi · eski belgelere skor cezası · aynı dosyadan en fazla 2 parça |
| Soru işleme | Kısaltma açma (İME, ÇAP, GANO…) · sohbet geçmişiyle takip sorusu tamamlama ("telefonu ne?", "peki ya elektrikte?") |
| Cevap sonrası | İsim doğrulama (bozulan soyadını belgedeki yazımla düzeltir) · belgede geçmeyen adresi ve tekrar eden cümleyi silme |
| Servis | FastAPI + Cloudflare quick tunnel (Colab'de) |
| Web | ASP.NET Core 8, tek sayfa sohbet arayüzü (`wwwroot/index.html`) |

## Klasörler

| Dosya | İçerik |
|---|---|
| `notebooks/AKUBot_API_v3.ipynb` | **Servisin son hali – bunu çalıştır.** v2 + özet kayıtları, bağlantı temizliği, 600 token cevap sınırı; zor ve genel test hücreleri |
| `notebooks/AKUBot_API_v2.ipynb` | Önceki servis (yedek) |
| `notebooks/AKUBot_RAG_v5.ipynb` | RAG indeksini kurma + 34 soruluk karşılaştırmalı test |
| `notebooks/AKUBot_RAG_v6.ipynb`, `AKUBot_RAG_v7.ipynb` | 93 soruluk test, reranker denemesi, düzeltmelerin tek tek ölçümü |
| `notebooks/AKUBot_RAG_v8.ipynb` | Madde bazlı belge parçalama denemesi (yayına alınmadı, bkz. RAPOR.md) |
| `notebooks/AKUBot_Egitim_v2.ipynb` | QLoRA ince ayar eğitimi |
| `notebooks/AKUBot_API.ipynb` | Servisin ilk sürümü |
| `web/AkubotWeb/` | ASP.NET Core uygulaması + sohbet arayüzü |

Veri ve büyük dosyalar (soru-cevap JSON'ları, PDF/DOCX belgeler, LoRA modeli, FAISS indeksi) GitHub'da değil, ortak Google Drive klasörü **AKUbot-LLM** içindedir.

## Nasıl çalıştırılır?

### Ön koşullar
- Google Drive'daki **AKUbot-LLM** klasörüne erişim. Klasör sana paylaşıldıysa Drive'ım'a kısayol olarak ekle (sağ tık → **Kısayol ekle** → Drive'ım). Notebook'lar `/content/drive/MyDrive/AKUbot-LLM/...` yolunu kullanır; kısayolun adı tam olarak `AKUbot-LLM` olmalı.
- Klasörde `RAG_Indeks/` (FAISS indeksi) bulunmalı. Yoksa önce `AKUBot_RAG_v5.ipynb` ile bir kez kur (`INDEKSI_YENIDEN_KUR = True`, ≈20 dk).
- Bilgisayarda **.NET 8 SDK** (`dotnet --version` → 8.x).

### 1. Yapay zeka servisini başlat (Colab)
1. `notebooks/AKUBot_API_v3.ipynb` dosyasını Colab'de aç (Dosya → Not defteri yükle, ya da Drive'daki kopyasına çift tıkla).
2. **Çalışma zamanı → Çalışma zamanı türünü değiştir → T4 GPU**.
3. **Çalışma zamanı → Tümünü çalıştır.** Drive izni sorulursa onayla. İlk açılış ≈5-8 dk (model indirilir).
4. **"7. Servisi başlat"** hücresi şunları yazdırır, bir sonraki adımda lazım:
   ```
   GENEL ADRES : https://xxxx-xxxx.trycloudflare.com
   API ANAHTARI: ...
   ```
5. **"8. Uçtan uca test"** hücresi birkaç örnek soruyu tünel üzerinden sorar; cevaplar geliyorsa servis hazır.
   `GENEL ADRES/docs` adresinden Swagger ile tarayıcıda da denenebilir.
6. "9. Testler" hücreleri isteğe bağlıdır (zor test ≈3 dk, genel test ≈11 dk); sonuçlar Drive'da `Test_Sonuclari/` klasörüne kaydedilir.

> Servis, Colab sekmesi açık kaldığı sürece çalışır. Colab yeniden başlarsa **adres ve anahtar değişir**; web uygulamasındaki ayarı da güncelle. Tünel adresi alınamazsa "7." hücresini tekrar çalıştır (3 kez dener).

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
Tarayıcıda **http://localhost:5098** adresini aç. Sağ üstte **Çevrimiçi** yazıyorsa bağlantı tamam.

> `appsettings.Local.json` git'e gönderilmez (`.gitignore`); API anahtarını repoya yazma.

### 3. Belge ya da soru-cevap eklemek
1. Yeni PDF/DOCX/XLSX/TXT ya da JSON dosyasını Drive'daki `AKUbot-LLM/2_VeriSeri_Paylaşımı/` altında ilgili bölüm klasörüne koy (bölüm, klasör adından anlaşılır).
2. `AKUBot_RAG_v5.ipynb`'yi `INDEKSI_YENIDEN_KUR = True` ile çalıştırıp indeksi yeniden kur.
3. `AKUBot_API_v3.ipynb`'yi baştan çalıştır, sonra genel testi çalıştırıp skorun düşmediğini kontrol et.

Genel sorular ("X hakkında bilgi ver") için hazır özet eklemek istersen `AKUBot_API_v3.ipynb` → "6b. v3 düzeltmeleri" hücresindeki `OZET_KAYITLARI` listesine `(bölüm, soru, cevap)` olarak ekle.

## API

`POST /sor` (FastAPI) — başlıkta `X-API-Key` zorunlu

```jsonc
// istek
{ "soru": "telefonu ne?",
  "gecmis": [ { "rol": "kullanici", "metin": "Elektrik Mühendisliği bölüm başkanı kim?" },
              { "rol": "asistan",   "metin": "Bölüm Başkanı Prof. Dr. Fatih Onur HOCAOĞLU'dur." } ] }
// cevap
{ "cevap": "...", "reddedildi": false, "sure_ms": 5200,
  "anlasilan_soru": "Elektrik Mühendisliği bölüm başkanı Prof. Dr. Fatih Onur HOCAOĞLU'nun telefon numarası nedir?",
  "kaynaklar": [ { "bolum": "Elektrik Mühendisliği", "dosya": "eemsoru.json", "etiket": "Soru-Cevap kaydı", "skor": 0.8 } ] }
```
ASP.NET tarafı aynı gövdeyi `POST /api/chat` ile alır ve servise iletir. `GET /saglik` servisin ayakta olup olmadığını döndürür.

## Bilinen sınırlamalar
- Servis Colab'e bağlı: kalıcı değil, ücretsiz oturumlar birkaç saat sonra kapanır.
- Resim olarak saklanan tablolar (laboratuvar listeleri) ve ders programı tabloları okunurken bilgi kaybolabiliyor.
- "X hakkında bilgi ver" sorularında hazır özet şimdilik sadece Bilgisayar Mühendisliği stajı için var.
- KYK, burs, yurt, günlük yemek menüsü ve diğer fakülteler için belge yok; bu sorular reddedilir.
- Net sorular 2-5 sn, uzun genel sorular ≈25 sn sürüyor (akışlı cevap yok).
