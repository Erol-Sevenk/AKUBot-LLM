# AKÜBot

Afyon Kocatepe Üniversitesi Mühendislik Fakültesi öğrencileri için Türkçe soru-cevap asistanı.
Fakülte belgeleri (yönergeler, akademik kadro, müfredatlar, staj rehberleri…) üzerinde **RAG** (belge destekli cevaplama) ile çalışır; cevapların altında dayandığı kaynakları gösterir, belgelerde olmayan sorularda uydurmak yerine öğrenci işlerine yönlendirir.

> Yapılanların ayrıntısı, test sonuçları ve eksikler için: **[RAPOR.md](RAPOR.md)**

## Mimari

```
Tarayıcı ──► ASP.NET Core (web/AkubotWeb) ──HTTPS + X-API-Key──► FastAPI (Colab, GPU) ──► RAG
  sohbet arayüzü     /api/chat                    Cloudflare tüneli        /sor            ├─ bge-m3 + FAISS (vektör)
                                                                                           ├─ BM25 (anahtar kelime)
                                                                                           └─ Qwen2.5-7B-Instruct (4-bit)
```

| Bileşen | Ayrıntı |
|---|---|
| Model | Qwen2.5-7B-Instruct, 4-bit (QLoRA ile ince ayarlı LoRA adaptörü de mevcut) |
| Embedding | `BAAI/bge-m3`, FAISS `IndexFlatIP` (5262 belge parçası) |
| Arama | Hibrit: %70 vektör + %30 BM25 · bölüm filtresi · eski belgelere skor cezası · aynı dosyadan en fazla 2 parça |
| Soru işleme | Kısaltma açma (İME, ÇAP, GANO…) · sohbet geçmişiyle takip sorusu tamamlama |
| Servis | FastAPI + Cloudflare quick tunnel (Colab'de) |
| Web | ASP.NET Core 8, tek sayfa sohbet arayüzü (`wwwroot/index.html`) |

## Sonuçlar (34 soruluk test seti)

| Sistem | Doğruluk |
|---|---|
| Sadece ince ayarlı model (LoRA) | 9/34 (%26) |
| Qwen + RAG | **33/34 (%97)** |
| LoRA + RAG | 33/34 (%97) |

İnce ayar tek başına kişi, oda numarası, tarih gibi kesin bilgileri öğretemedi (bölümleri karıştırıp isim uydurdu); RAG ile doğruluk %97'ye çıktı. Servis varsayılan olarak **Qwen + RAG** kullanır (LoRA'lı sürüm bazen belgedeki bilgiyi göz ardı etti).

## Klasörler

| Klasör | İçerik |
|---|---|
| `notebooks/AKUBot_API.ipynb` | **Servisi çalıştıran notebook** (Colab) |
| `notebooks/AKUBot_RAG_v5.ipynb` | RAG indeksini kurma + 34 soruluk karşılaştırmalı test |
| `notebooks/AKUBot_Egitim_v2.ipynb` | QLoRA ince ayar eğitimi |
| `web/AkubotWeb/` | ASP.NET Core uygulaması + sohbet arayüzü |

Veri ve büyük dosyalar (düzeltilmiş soru-cevap JSON'ları, LoRA modeli, FAISS indeksi, PDF/DOCX belgeler) GitHub'da değil, ortak Google Drive klasörü **`AKUbot-LLM`** içindedir.

## Kurulum

### Ön koşullar
- Google Drive'da paylaşılan **`AKUbot-LLM`** klasörüne erişim. Paylaşılan klasörü *Drive'ım*'a **kısayol olarak ekle** (sağ tık → *Kısayol ekle → Drive'ım*). Notebook'lar `/content/drive/MyDrive/AKUbot-LLM/...` yolunu kullanır; kısayolun adı tam olarak `AKUbot-LLM` olmalı.
- [.NET 8 SDK](https://dotnet.microsoft.com/download/dotnet/8.0) (`dotnet --version` → 8.x)

### 1. Yapay zeka servisini başlat (Colab)
1. `notebooks/AKUBot_API.ipynb` dosyasını Colab'de aç (*Dosya → Not defteri yükle* ya da GitHub sekmesinden).
2. *Çalışma zamanı → Çalışma zamanı türünü değiştir → **T4 GPU***.
3. *Çalışma zamanı → **Tümünü çalıştır*** (ilk açılış ~5 dk: model indirilir). Drive izni sorulursa onayla.
4. 7. hücre şunları yazdırır — bir sonraki adımda lazım:
   ```
   GENEL ADRES : https://xxxx-xxxx.trycloudflare.com
   API ANAHTARI: ...
   ```
   `GENEL ADRES/docs` adresinden Swagger ile tarayıcıda deneyebilirsin.

> Servis, Colab sekmesi açık kaldığı sürece çalışır. Colab yeniden başlarsa adres ve anahtar değişir.

### 2. Web uygulamasını çalıştır
```bash
cd web/AkubotWeb
cp appsettings.Local.ornek.json appsettings.Local.json      # Windows: copy appsettings.Local.ornek.json appsettings.Local.json
```
`appsettings.Local.json` içine Colab'in verdiği adresi ve anahtarı yaz, sonra:
```bash
dotnet run
```
Terminalde yazan adresi (ör. `http://localhost:5098`) tarayıcıda aç. Sağ üstteki nokta yeşilse bağlantı tamam.

`appsettings.Local.json` git'e **gönderilmez** (`.gitignore`); herkes kendi Colab adresini yazar.

## API

`POST /sor` (FastAPI) — başlıkta `X-API-Key` zorunlu

```json
// istek
{ "soru": "telefonu ne?",
  "gecmis": [ { "rol": "kullanici", "metin": "Elektrik Mühendisliği bölüm başkanı kim?" },
              { "rol": "asistan",   "metin": "Bölüm Başkanı Prof. Dr. Fatih Onur HOCAOĞLU'dur." } ] }
// cevap
{ "cevap": "...", "reddedildi": false, "sure_ms": 5200,
  "anlasilan_soru": "Elektrik Mühendisliği bölüm başkanı Prof. Dr. Fatih Onur HOCAOĞLU'nun telefon numarası nedir?",
  "kaynaklar": [ { "bolum": "Elektrik Mühendisliği", "dosya": "eemsoru.json", "etiket": "Soru-Cevap kaydı", "skor": 0.8 } ] }
```
ASP.NET tarafı aynı gövdeyi `POST /api/chat` ile alır ve servise iletir.

## Bilinen sınırlamalar
- Servis Colab'e bağlı: kalıcı değil, ücretsiz oturumlar birkaç saat sonra kapanır.
- OCR ile okunan tablolu görsellerde (laboratuvar listeleri vb.) sütun yapısı kaybolabilir.
- 4 kelime ve altındaki kısa yeni konular bazen takip sorusu sanılabilir ("Anlaşılan soru" satırından kontrol edilebilir).
- Belgeler güncellenince `AKUBot_RAG_v5.ipynb` ile indeks yeniden kurulmalı (`INDEKSI_YENIDEN_KUR = True`).
