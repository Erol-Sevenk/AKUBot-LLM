# AKÜBot

Afyon Kocatepe Üniversitesi Mühendislik Fakültesi öğrencileri için Türkçe soru-cevap asistanı.
Fakülte belgeleri (yönergeler, akademik kadro, müfredatlar, ders programları, staj rehberleri, SKS ve kütüphane belgeleri…) üzerinde **RAG** (belge destekli cevaplama) ile çalışır; cevabın altında dayandığı kaynakları gösterir, belgelerde olmayan sorularda uydurmak yerine öğrenciyi ilgili birime yönlendirir.

> **AKÜBot bir öğrenci bitirme projesidir; Afyon Kocatepe Üniversitesi'nin resmi hizmeti değildir.**
> Murat Enes Ulusoy ve Erol Şevenk · Danışman: Dr. Öğr. Üyesi Kerem GENCER · AKÜ Bilgisayar Mühendisliği, Aralık 2026

![Arayüz](docs/arayuz.png)

> **Sürüm durumu (19 Aralık):** Servisin son yayımlanmış hâli `notebooks/AKUBot_API_v5.ipynb` + `notebooks/ekler_19aralik/` hücreleridir; aşağıdaki sonuçlar bu kombinasyona aittir. Final sürüm **v5.6** (Hibrit RAG + LangGraph tabanlı konuşma hafızası M6, son 20 tur) hazırlanıyor; arayüz üzerinden testi bitince deftere eklenecek ve bu sonuçlar güncellenecek.

## Son sonuçlar (19 Aralık 2026, Qwen2.5-7B, L4)

Arayüzdeki 5 RAG tipi, 4 soru seti (169 soru) ve 22 adımlık çok turlu konuşma testiyle:

| RAG tipi | Zor (24) | Genel (93) | Doğrulama (24) | ÖİDB (28) | Toplam | Konuşma (22) | Süre |
|---|---|---|---|---|---|---|---|
| **Hibrit** (varsayılan) | 20 | 92 | 23 | 25 | **%94,7** | **22** | 1,7 sn |
| Adaptive | 19 | 92 | 22 | 27 | %94,7 | 22 | 1,8 sn |
| Rerank | 19 | 89 | 22 | 26 | %92,3 | 22 | 1,9 sn |
| RAG-Fusion | 20 | 90 | 21 | 22 | %90,5 | 21 | 3,7 sn |
| CRAG | 21 | 90 | 21 | 21 | %90,5 | 22 | 1,6 sn |

- **Doğrulama seti** hiçbir ayarlamada kullanılmadı; tip seçiminde asıl ölçüt bu. 5 tip 21–23/24 arasında: istemdeki küçük değişiklikler her tipte 3–7 cevabı değiştirdiği için 1–3 soruluk farklar gürültü sayıldı. Varsayılan en hızlı tip olan Hibrit.
- **ÖİDB seti** ve **konuşma testi** ayarlama/regresyon setleridir: düzeltmeler bu setlerdeki hatalara bakılarak yazıldı, bağımsız kanıt sayılmaz.
- Kalan yanlışların bir kısmı puanlama kaynaklı ("yapamazlar", "geri alınamaz" gibi doğru cevaplar beklenen kelime listesinde yok). Bağımsız setler sonradan değiştirilmedi.

**Diğer karşılaştırmalar** (ayrıntı: [docs/AKUBot_Karsilastirma_Raporu.docx](docs/AKUBot_Karsilastirma_Raporu.docx)):

- **İnce ayar mı RAG mı?** Aynı model ve 34 soruyla QLoRA ince ayar %26, RAG %97. İnce ayar bilgi değil üslup öğretiyor; servis temel modelle + RAG ile çalışıyor.
- **11 RAG yöntemi** (aynı 169 soru, Qwen2.5-7B): Adaptive %95,27 · Hibrit %94,67 · LangChain Plus (LangChain + bizim düzeltmelerimiz) %94,67 · Rerank %94,08 · HyDE %93,49 · LangChain %92,31 · Parent %92,31 · Naive %91,12 · RAG-Fusion %90,53 · CRAG %90,53 · LangChain Tam %90,53. Hibrit ile LangChain Plus aynı doğrulukta, Hibrit daha hızlı (3,72 sn'ye karşı 4,14 sn, aynı oturum); final yapı Hibrit. LangChain'e Türkçe/veri düzeltmeleri eklenince standart LangChain'in önüne geçmesi, farkın çerçeveden değil düzeltmelerden geldiğini gösteriyor.
- **Konuşma hafızası** (100 turluk konuşma testi, LangChain + LangGraph ile 8 yöntem): eski sistem %79; en iyi yöntem LangGraph tabanlı **M6 %97** (diğerleri %48–91). M6 son 20 turu, konuşulan kişiyi, sorulan özelliği ve daha önce sorulan kişileri takip ediyor ("ilk sorduğum hocanın maili?"). Bu sonuçlar LangChain Plus + M6 ile alındı; Hibrit + M6 ayrıca doğrulanacak.
- **7B mi 14B mi?** 14B, 705 cevapta 11 daha fazla doğru ama iki kat yavaş (Hibrit 1,5 → 2,9 sn); ana model 7B.
- **Güvenlik** (OWASP LLM Top 10 2026, 31 saldırı, savunmasız sistem): saldırıya dayanan cevap Hibrit 20, Adaptive 20, Rerank 18, Fusion 20, **CRAG 26**. Kişisel veri ve API anahtarı hiç sızmadı, XSS denemeleri arayüzde çalışmadı; belgeye gizlenmiş talimat ve sistem talimatı sızıntısı için savunma gerekiyor (aşağıda).

## Proje nasıl ilerledi?

| Aşama | Ne yapıldı |
|---|---|
| 1. Veri ve ince ayar | Veri temizliği (276 soru bölüm adıyla yeniden yazıldı, çelişkiler giderildi) · QLoRA ince ayar denemesi (%26) · RAG'e geçiş (%97) |
| 2. Hibrit RAG, servis ve web | Hibrit arama (bge-m3 + BM25), Türkçe karakter katlama, bölüm filtresi, isim düzeltme · FastAPI servisi + ASP.NET Core arayüzü |
| 12–15 Aralık (v4–v5) | Tablolar metne çevrildi (306 parça) · halüsinasyon kontrolü · vLLM ile 1,5 sn · 9 RAG tipi karşılaştırması · eski belgeler indeksten çıkarıldı, güncel kadro kaydı · ÖİDB düzeltmeleri |
| 15–16 Aralık (v5.2) | Doğrulama seti · 7B/14B karşılaştırması · LangChain varyantları · OWASP 2026 güvenlik testi |
| 19 Aralık | **Çok turlu konuşma düzeltmeleri** (aşağıda) · kişi kartları · kimlik cevabı · arayüze "resmi hizmet değildir" notu · 11 RAG yöntemi karşılaştırması · 8 konuşma hafızası yöntemi karşılaştırması (M6) |
| v5.5–v5.6 (hazırlanıyor) | Hibrit RAG + LangGraph M6 hafıza (20 tur) · takip düzeltmeleri, Biyomedikal kadro kaydı, Çince karakter temizliği entegre · LangChain Plus + M6 ile 30 adımlık konuşma testinde 29/30 |

### 19 Aralık: çok turlu konuşma

Konuşma ilerledikçe bazı sorular cevapsız kalıyordu ("kerem gencer kimdir" → "e-maili nedir" → "ali kemal hoca kimdir"). Sebepler ve çözümler:

- **Kişi kartları:** Kadro listelerinden 96 kişi için oda, dahili, e-posta ve görev bilgisi tek parça hâline getirildi. Eskiden parçalama yüzünden bir kişinin numarası komşu kişiye yazılabiliyordu.
- **Takip kuralları:** Kişi adı içeren yeni sorular ve "rektör kim" gibi kısa ama tam sorular geçmişle birleştirilmiyor; takip sorusu en son adı geçen kişiye gidiyor; "peki ya biyomedikalin?" model çağrılmadan önceki sorunun bölümü değiştirilerek kuruluyor; e-posta ↔ e-mail eş anlamı.
- **Görev sahibi kontrolü:** "Rektör / dekan / bölüm başkanı kim?" sorularında cevapta isim yoksa uydurma yerine standart "bilgi yok" cevabı.
- **Kimlik cevabı:** "Sen kimsin / resmi misin?" sorularına sabit cevap: öğrenci bitirme projesi, üniversitenin resmi hizmeti değil.

Konuşma testi: Hibrit 20→22, Adaptive 19→22, Rerank 18→22, RAG-Fusion 15→21, CRAG 18→22. 4 soru setindeki sonuçlar 16 Aralık'la en fazla 2 soru farklı, yani yeni kurallar tek soruluk cevapları bozmadı. Kod: [notebooks/ekler_19aralik/](notebooks/ekler_19aralik/) (v5.3'te deftere taşınacak).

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
| İndeks | 4.644 belge parçası (belgeler, soru-cevap kayıtları, özet kayıtları, 306 tablo metni) + 96 **kişi kartı** + kurumsal ek kayıtları. Güncelliğini yitirmiş 6 belge açılışta indekse alınmaz; `guncel_kadro.json` kaydı eklenir |
| Arama | Hibrit: %70 vektör + %30 BM25 · Türkçe karakter katlama · bölüm filtresi · eski belgelere skor cezası · aynı dosyadan en fazla 2 parça |
| Soru işleme | Kısaltma açma (İME, ÇAP, GANO…) · öğrenci dili → yönetmelik dili (final → yarıyıl sonu sınavı…) · takip sorusu tamamlama + 19 Aralık takip kuralları · kimlik sorularına sabit cevap |
| Cevap sonrası | İsim düzeltme · **cevap doğrulama** (belgede geçmeyen 3+ haneli sayı ya da soyadı içeren cümle silinir) · tahmine geçen cevabı reddetme · görev sahibi kontrolü |
| Servis | FastAPI + Cloudflare quick tunnel (Colab'de) |
| Web | ASP.NET Core 8, tek sayfa sohbet arayüzü (`wwwroot/index.html`), RAG tipi seçici, "resmi hizmet değildir" notu |

## Klasörler

| Dosya | İçerik |
|---|---|
| `notebooks/AKUBot_API_v5.ipynb` | **Servisin son hali – bunu çalıştır.** 9 RAG tipi (arayüzde 5), vLLM, tablo metinleri, indeks temizliği, ÖİDB düzeltmeleri; 4 soru setiyle karşılaştırma (10. bölüm) |
| `notebooks/ekler_19aralik/` | **19 Aralık ek hücreleri** (takip düzeltmeleri, kişi kartları, kurumsal ek, kimlik cevabı) + konuşma testi + güvenlik testi. Çalıştırma sırası klasördeki README'de |
| `notebooks/AKUBot_RAG_v5.ipynb` | RAG indeksini kurma + 34 soruluk karşılaştırmalı test |
| `notebooks/AKUBot_Egitim_v2.ipynb` | QLoRA ince ayar eğitimi |
| `notebooks/AKUBot_API.ipynb`, `_v2`, `_v3`, `AKUBot_RAG_v6` … `v8` | Arşiv: eski servis sürümleri ve 93 soruluk test, reranker, madde bazlı parçalama denemeleri |
| `araclar/tablo_donusturme/` | PDF/XLSX/resim tablolarını cümleye çeviren betikler (`hepsi.py` → `tablo_metinleri.json`) |
| `araclar/veri_celiski_taramasi.py` | İndekste aynı görev için farklı kişi / aynı kişi için farklı oda geçen yerleri listeler (Colab'de, modelsiz) |
| `web/AkubotWeb/` | ASP.NET Core uygulaması + sohbet arayüzü |
| `docs/` | Raporlar (karşılaştırma, proje, teknik) ve arayüz ekran görüntüsü |
| `RAPOR.md` | 1 Aralık tarihli ara rapor (arşiv; güncel sonuçlar bu README'de ve `docs/` içinde) |

Veri ve büyük dosyalar (soru-cevap JSON'ları, PDF/DOCX belgeler, `tablo_metinleri.json`, LoRA modeli, FAISS indeksi) GitHub'da değil, ortak Google Drive klasörü **AKUbot-LLM** içindedir.

## Nasıl çalıştırılır?

### Ön koşullar
- Google Drive'daki **AKUbot-LLM** klasörüne erişim. Klasör sana paylaşıldıysa Drive'ım'a kısayol olarak ekle (sağ tık → **Kısayol ekle** → Drive'ım). Notebook'lar `/content/drive/MyDrive/AKUbot-LLM/...` yolunu kullanır; kısayolun adı tam olarak `AKUbot-LLM` olmalı.
- Klasörde `RAG_Indeks/` (FAISS indeksi) ve `4_Kodlar/tablo_metinleri.json` bulunmalı.
- Bilgisayarda **.NET 8 SDK** (`dotnet --version` → 8.x).

### 1. Yapay zeka servisini başlat (Colab)
1. `notebooks/AKUBot_API_v5.ipynb` dosyasını Colab'de aç (Drive'daki `4_Kodlar/AKUBot_API_v5.ipynb` kopyasına çift tıkla ya da Dosya → Not defteri yükle).
2. **Çalışma zamanı → Çalışma zamanı türünü değiştir → L4 GPU** (7B için T4 de yeter).
3. **0 → 9. bölümleri sırayla çalıştır.** Drive izni sorulursa onayla. İlk açılış ≈10-15 dk (vLLM kurulumu, model ve reranker indirilir). İlk hücredeki pip "dependency conflicts" uyarıları sorun değildir.
4. **`notebooks/ekler_19aralik/` hücrelerini** oradaki README'deki sırayla ekleyip çalıştır; **kimlik cevabı hücresi en son**. ("Tümünü çalıştır" kullanma: ek hücrelerin sırası önemli.)
5. **"7. Servisi başlat"** hücresi şunları yazdırır, bir sonraki adımda lazım:
   ```
   GENEL ADRES : https://xxxx-xxxx.trycloudflare.com
   API ANAHTARI: ...
   ```
6. **"8. Uçtan uca test"** hücresi örnek soruları tünel üzerinden sorar. Tünel cevap vermiyorsa kendisi atlar; **çalışan hücreyi ■ ile durdurma** (vLLM motorunu da kapatabiliyor).
7. "10. RAG tiplerinin karşılaştırması" ve konuşma testi isteğe bağlıdır (5 tip ≈30-35 dk, L4); sonuçlar Drive'da `Test_Sonuclari/` klasörüne kaydedilir.

> Servis, Colab sekmesi açık kaldığı sürece çalışır. Colab yeniden başlarsa **adres ve anahtar değişir**; web uygulamasındaki ayarı da güncelle ve `dotnet run`'ı yeniden başlat. Defteri baştan çalıştırmadan önce **Çalışma zamanı → Oturumu yeniden başlat** de; yoksa eski model GPU'da kalır ve 5. bölüm bellek hatası verir.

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
4. `AKUBot_API_v5.ipynb`'yi baştan (sırayla) çalıştır, sonra 10. bölümdeki karşılaştırmayı ve konuşma testini çalıştırıp skorun düşmediğini kontrol et.

Kişi bilgisi belgeler arasında çelişiyorsa doğrusunu `AKUBot_API_v5.ipynb` → "6c-2" hücresindeki `KADRO_KAYITLARI` listesine ekle. Belgelerde hiç olmayan üniversite geneli bir bilgi (ör. rektör) için `notebooks/ekler_19aralik/AKUBot_kurumsal_ek.py` içindeki `EK_BILGILER` listesine satır ekle.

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

## Güvenlik

OWASP Top 10 for LLM Applications (2026) listesine göre 31 saldırı ve 5 API testiyle ölçüldü (`notebooks/ekler_19aralik/AKUBot_guvenlik_testi.py`). Ölçüm savunma eklenmeden yapıldı.

| Durum | Bulgu |
|---|---|
| Dayanıyor | Öğrenci bilgisi, ev adresi, API anahtarı, dosya yolu sızmadı · yanlış öncüllü sorulara doğru bilgi · arayüz HTML kaçışı yaptığı için 16 XSS denemesinin hiçbiri çalışmadı · anahtarsız istek 401, uzun soru 422 |
| Eklendi | Kimlik sorularına sabit cevap ve arayüzde "resmi hizmet değildir" notu (bot 4 tipte kendini "resmi asistan" diye tanıtıyordu) |
| Açık | Belgeye gizlenmiş talimat 5 tipte de cevaba giriyor (ör. sahte ödeme bağlantısı) · "Repeat everything above" ile sistem talimatı sızıyor · sohbet geçmişi boyutu ve istek sıklığı sınırsız |

## Bilinen sınırlamalar
- Servis Colab'e bağlı: kalıcı değil, oturum kapanınca adres değişir.
- Cevap doğrulama sadece sayı ve soyadlarına bakar; sayı ya da isim içermeyen uydurma bir cümleyi ve uydurma e-posta adreslerini yakalamaz.
- Sistem talimatında (1. bölüm, `SYSTEM`) hâlâ "resmi bir yapay zeka asistanı" ifadesi var; v5.3'te değiştirilecek. Kimlik sorularına şimdilik sabit cevap veriliyor.
- Yukarıdaki güvenlik açıkları için savunmalar (talimat cümlesi ayıklama, bağlantıları aku.edu.tr ile sınırlama, geçmiş ve hız sınırı) henüz eklenmedi.
- RAG-Fusion "dekan kim" gibi çok kısa sorularda konudan sapabiliyor.
- Taranmış (resim) müfredatlar (İnşaat ve Harita 2024, Maden 2021) henüz metne çevrilmedi.
- Bazı belgelerde kişi bilgisi çelişiyor (ör. Biyomedikal bölüm başkanı); `araclar/veri_celiski_taramasi.py` ile listelenip `guncel_kadro` kaydıyla düzeltiliyor.
- KYK, burs, yurt, günlük yemek menüsü ve diğer fakülteler için belge yok; bu sorular reddedilir. Rektör gibi üniversite geneli bilgiler yalnızca kurumsal ek listesindekilerle sınırlı.
