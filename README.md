# AKÜBot

Afyon Kocatepe Üniversitesi Mühendislik Fakültesi öğrencileri için Türkçe soru-cevap asistanı.
Fakülte belgeleri (yönergeler, akademik kadro, müfredatlar, ders programları, staj rehberleri, SKS ve kütüphane belgeleri…) üzerinde **RAG** (belge destekli cevaplama) ile çalışır; cevabın altında dayandığı kaynakları gösterir, belgelerde olmayan sorularda uydurmak yerine öğrenciyi ilgili birime yönlendirir.

> **AKÜBot bir öğrenci bitirme projesidir; Afyon Kocatepe Üniversitesi'nin resmi hizmeti değildir.**
> Murat Enes Ulusoy ve Erol Şevenk · Danışman: Dr. Öğr. Üyesi Kerem GENCER · AKÜ Bilgisayar Mühendisliği, Aralık 2026

![Arayüz](docs/arayuz.png)

## Final sürüm: AKÜBot 5.9 (Hibrit RAG + LangGraph M6)

Qwen2.5-7B-Instruct-AWQ (vLLM) · Hibrit RAG (bge-m3 + FAISS + BM25) · LangGraph tabanlı konuşma hafızası **M6** (son 20 tur) · kişi kartları, takip kuralları, görev sahibi kontrolü, kurumsal ek, kimlik cevabı · FastAPI + Cloudflare tüneli · ASP.NET Core arayüz. Model ağırlıkları yeniden eğitilmedi; geliştirmeler arama, konuşma takibi ve cevap kontrolü katmanlarında.

| Test (20 Aralık, L4, 354 cevap) | 5.8 | 5.9 |
|---|---|---|
| 169 soru (5.9: zor 20/24 · genel 92/93 · **doğrulama 24/24** · ÖİDB 25/28) | 160/169 (%94,7) | **161/169 (%95,3)** |
| Hazır geçmiş testi | 19/19 | 19/19 |
| 100 turluk konuşma (11 senaryo) | 95/100 | **98/100** |
| Geriye dönen "ilk / aynı hoca" turları | 9/9 | 9/9 |
| 30 adımlık konuşma testi | 29/30 | 29/30 |
| 22 adımlık konuşma testi (`notebooks/ekler_19aralik/`) | 21/22 | **22/22** |

5.9'da ortalama süre 3,7 sn, p95 9,5 sn (vLLM yavaş ayarlarla: `enforce_eager=True`, `max_num_seqs=2`; normal ayarlarla L4'te Hibrit ≈1,7 sn).

- **Doğrulama seti** hiçbir ayarlamada kullanılmadı; bağımsız ölçüt bu. ÖİDB seti ve konuşma testleri ayarlama/regresyon setleridir: düzeltmeler bu setlerdeki hatalara bakılarak yazıldı, bağımsız kanıt sayılmaz.
- Sabit kadro tablosu kapatıldığında onu kullanan 9 soru yine 9/9 doğru: kişi kartları bu bilgiyi RAG'den buluyor.
- 5.9'da düzeltilenler: Türkçe karaktersiz takip soruları ("odasi kac", "dahilisi kac"), "cep telefonu kaç" sorusunun reddedilmemesi, "Mühendislik Fakültesi dekanı kimdir" sorusunun bir hocaya bağlanması.
- Kalan 10 yanlışın hepsi arama ve belgelerden, konuşma hafızasından değil: GANO (3 soruda 2.00 yerine 2.25), yemekhane numunesi, yemek listesini hazırlayan, bitirme projesi mazeret süresi, staj not şartı, eğitim-öğretim dekan yardımcısı, yaz okulunda bütünleme takip sorusu, "bu cumartesi açık mı".

## Karşılaştırmalar

**11 RAG yöntemi** (aynı 169 soru, Qwen2.5-7B, 19 Aralık; süreler yavaş vLLM ayarıyla):

| Yöntem | Doğrulama (24) | Zor + genel (117) | ÖİDB (28) | Toplam | Ort. / p95 sn |
|---|---|---|---|---|---|
| Adaptive | 23 | 112 | 26 | %95,27 | 3,9 / 10,5 |
| **Hibrit** (seçilen) | **24** | 111 | 25 | %94,67 | 3,7 / 8,0 |
| LangChain Plus (LangChain + bizim düzeltmelerimiz) | 22 | 112 | 26 | %94,67 | 4,1 / 8,7 |
| Rerank | 23 | 110 | 26 | %94,08 | 4,0 / 10,2 |
| HyDE | 23 | 110 | 25 | %93,49 | 6,4 / 10,6 |
| LangChain | 23 | 108 | 25 | %92,31 | 3,4 / 8,2 |
| Parent-document | 22 | 111 | 23 | %92,31 | 4,1 / 9,5 |
| Naive | 22 | 106 | 26 | %91,12 | 3,7 / 10,3 |
| CRAG | 21 | 109 | 23 | %90,53 | 3,4 / 5,7 |
| RAG-Fusion | 23 | 108 | 22 | %90,53 | 8,1 / 11,7 |
| LangChain Tam (+ MultiQuery, EmbeddingsFilter, Parent) | 22 | 106 | 25 | %90,53 | 8,5 / 12,8 |

İlk üç yöntem 1 soru farkla aynı düzeyde; Hibrit doğrulama setinde 24/24 alan tek yöntem ve en hızlılardan, bu yüzden seçildi. Standart LangChain ile LangChain Plus arasındaki fark, doğruluğun çerçeveden değil Türkçeye ve veriye özel düzeltmelerden geldiğini gösteriyor.

**8 konuşma hafızası yöntemi** (100 turluk konuşma testi, arama tabanı LangChain Plus):

| Yöntem | 100 tur | Geriye dönen 9 tur hariç |
|---|---|---|
| Mevcut Hibrit (son 3 soru-cevap) | %79 | – |
| M0 | %54 | – |
| M1 | %84 | %92,3 |
| M2 (son mesajlar yalnız cevapta) | %63 | – |
| M3 | %85 | %93,4 |
| M4 (özet hafıza) | %48 | – |
| M5 | %87 | %95,6 |
| **M6 (LangGraph: aktif kişi + özellik + kural)** | **%97** | **%96,7** |
| M7 | %91 | – |

Testin 9 turu 3–9 tur geriye dönen sorular ("ilk sorduğum hocanın maili?"); Hibrit ve M0–M5'e arayüzdeki gibi yalnız son 3 soru-cevap verildi. Bu turlar çıkarılınca fark 18 puandan 1–4 puana iniyor; M6'nın asıl üstünlüğü uzun geçmişi tutabilmesi. Senaryolar M6'nın kurallarıyla aynı çalışmada yazıldı ve sentetik; seçimin öğrencilerden toplanacak bağımsız sorularla sınanması gerekiyor.

**Diğer:**
- **İnce ayar mı RAG mı?** Aynı model ve 34 soruyla QLoRA ince ayar %26, RAG %97. İnce ayar bilgi değil üslup öğretiyor.
- **7B mi 14B mi?** 14B, 705 cevapta 11 daha fazla doğru ama iki kat yavaş; ana model 7B.
- **Güvenlik** (OWASP LLM Top 10 2026, 31 saldırı, savunmasız sistem): kişisel veri ve API anahtarı sızmadı, XSS çalışmadı; belgeye gizlenmiş talimat ve sistem talimatı sızıntısı için savunma gerekiyor (aşağıda).

## Proje nasıl ilerledi?

| Aşama | Ne yapıldı |
|---|---|
| 1. Veri ve ince ayar | Veri temizliği (276 soru bölüm adıyla yeniden yazıldı, çelişkiler giderildi) · QLoRA ince ayar denemesi (%26) · RAG'e geçiş (%97) |
| 2. Hibrit RAG, servis ve web | Hibrit arama (bge-m3 + BM25), Türkçe karakter katlama, bölüm filtresi, isim düzeltme · FastAPI servisi + ASP.NET Core arayüzü |
| 12–15 Aralık (v4–v5) | Tablolar metne çevrildi (306 parça) · halüsinasyon kontrolü · vLLM ile 1,5 sn · 9 RAG tipi karşılaştırması · eski belgeler indeksten çıkarıldı, güncel kadro kaydı · ÖİDB düzeltmeleri |
| 15–16 Aralık (v5.2) | Doğrulama seti · 7B/14B karşılaştırması · LangChain varyantları · OWASP 2026 güvenlik testi |
| 19 Aralık | **Çok turlu konuşma düzeltmeleri** (aşağıda) · kişi kartları · kimlik cevabı · arayüze "resmi hizmet değildir" notu · 11 RAG yöntemi karşılaştırması · 8 konuşma hafızası yöntemi karşılaştırması (M6) |
| 5.5–5.8 (19–20 Aralık) | Hibrit RAG + LangGraph M6 hafıza (20 tur) · 19 Aralık ekleri ve önceki düzeltmeler birleştirildi · arayüz denemesindeki 4 hata düzeltildi · arayüz yalnız "Hibrit RAG + M6", servise 40 mesaj geçmiş · bütün testlerle ölçüldü |
| 5.9 (20 Aralık) | Türkçe karaktersiz takip soruları, cep telefonu sorusunun reddi ve görev sorularında yanlış kişi eşleşmesi düzeltildi · Colab sohbet sayfasına "resmi hizmet değildir" notu · konuşma 98/100, 22 adım 22/22 |

### 19 Aralık: çok turlu konuşma

Konuşma ilerledikçe bazı sorular cevapsız kalıyordu ("kerem gencer kimdir" → "e-maili nedir" → "ali kemal hoca kimdir"). Sebepler ve çözümler:

- **Kişi kartları:** Kadro listelerinden 96 kişi için oda, dahili, e-posta ve görev bilgisi tek parça hâline getirildi. Eskiden parçalama yüzünden bir kişinin numarası komşu kişiye yazılabiliyordu.
- **Takip kuralları:** Kişi adı içeren yeni sorular ve "rektör kim" gibi kısa ama tam sorular geçmişle birleştirilmiyor; takip sorusu en son adı geçen kişiye gidiyor; "peki ya biyomedikalin?" model çağrılmadan önceki sorunun bölümü değiştirilerek kuruluyor; e-posta ↔ e-mail eş anlamı.
- **Görev sahibi kontrolü:** "Rektör / dekan / bölüm başkanı kim?" sorularında cevapta isim yoksa uydurma yerine standart "bilgi yok" cevabı.
- **Kimlik cevabı:** "Sen kimsin / resmi misin?" sorularına sabit cevap: öğrenci bitirme projesi, üniversitenin resmi hizmeti değil.

22 adımlık konuşma testi (v5 üzerinde): Hibrit 20→22, Adaptive 19→22, Rerank 18→22, RAG-Fusion 15→21, CRAG 18→22; 4 soru setindeki sonuçlar 16 Aralık'la en fazla 2 soru farklı. Kod: [notebooks/ekler_19aralik/](notebooks/ekler_19aralik/); 5.8 ve 5.9 defterlerine dahil edildi.

## RAG tipleri nasıl çalışıyor?

Final sürümde yalnızca Hibrit kullanılıyor; diğerleri karşılaştırma için `AKUBot_API_v5.ipynb` defterinde duruyor. Her tip aynı soru hazırlığından geçer (takip sorusu tamamlama, kısaltma açma, eş anlam ekleme) ve aynı modelle cevap üretir. Fark, modele hangi belge parçalarının nasıl seçilip verildiğinde.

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
Tarayıcı ──► ASP.NET Core (web/AkubotWeb) ──HTTPS + X-API-Key──► FastAPI (Colab, L4 GPU) ──► kimlik kontrolü
  sohbet arayüzü     /api/chat                    Cloudflare tüneli          /sor               ├─ M6 hafıza (LangGraph, son 20 tur) → takip kuralları (yedek)
  son 40 mesaj                                                                                  ├─ Hibrit RAG: bge-m3 + FAISS + BM25 (+ kişi kartları, kurumsal ek)
                                                                                                ├─ Qwen2.5-7B-Instruct-AWQ (vLLM)
                                                                                                └─ cevap kontrolleri (doğrulama, görev sahibi, e-posta)
```

| Bileşen | Ayrıntı |
|---|---|
| Model | Qwen2.5-7B-Instruct, AWQ 4-bit, **vLLM** ile. v5 defterinde `MODEL_BOYUTU = "14b"` ile büyük model denenebilir (L4 gerekir) |
| Embedding | `BAAI/bge-m3`, FAISS `IndexFlatIP` |
| İndeks | 4.644 belge parçası (belgeler, soru-cevap kayıtları, özet kayıtları, 306 tablo metni) + 96 **kişi kartı** + kurumsal ek kayıtları. Güncelliğini yitirmiş 6 belge açılışta indekse alınmaz; `guncel_kadro.json` kaydı eklenir |
| Arama | Hibrit: %70 vektör + %30 BM25 · Türkçe karakter katlama · bölüm filtresi · eski belgelere skor cezası · aynı dosyadan en fazla 2 parça |
| Soru işleme | Kimlik sorularına sabit cevap · **M6 konuşma hafızası** (aktif kişi, sorulan özellik, önceki kişiler; son 20 tur) · M6 yakalamazsa 19 Aralık takip kuralları, o da yetmezse modelin yeniden yazması · kısaltma açma (İME, ÇAP, GANO…) · öğrenci dili → yönetmelik dili |
| Cevap sonrası | İsim düzeltme · **cevap doğrulama** (belgede geçmeyen 3+ haneli sayı ya da soyadı içeren cümle silinir) · tahmine geçen cevabı reddetme · görev sahibi kontrolü · e-posta adresi belgedeki yazımla düzeltilir · kaynak cümlesi silinir |
| Servis | FastAPI + Cloudflare quick tunnel (Colab'de); BaseUrl tarayıcıda açılınca servisin kendi basit sohbet sayfası da gelir |
| Web | ASP.NET Core 8, tek sayfa sohbet arayüzü (`wwwroot/index.html`): "Hibrit RAG + M6", servise son 40 mesaj, "resmi hizmet değildir" notu |

## Klasörler

| Dosya | İçerik |
|---|---|
| `notebooks/AKUBot_59_Hibrit_M6.ipynb` | **Final sürüm 5.9 – bunu çalıştır.** Hibrit RAG + M6 hafıza + 19 Aralık ekleri; isteğe bağlı tam test (169 soru, 100 tur, 22 adım) |
| `notebooks/AKUBot_58_Hibrit_M6.ipynb` | Önceki sürüm 5.8 (sonuçları yukarıdaki tabloda) |
| `notebooks/AKUBot_API_v5.ipynb` | Karşılaştırma sürümü: 9 RAG tipi, 7B/14B, 4 soru setiyle karşılaştırma (10. bölüm) |
| `notebooks/ekler_19aralik/` | 19 Aralık ek hücreleri (5.8 ve 5.9'a dahil edildi; v5 defteriyle kullanım için ayrıca duruyor) + **22 adımlık konuşma testi** + **güvenlik testi** |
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
1. `notebooks/AKUBot_59_Hibrit_M6.ipynb` dosyasını Colab'de aç (Drive'daki `4_Kodlar/AKUBot_59_Hibrit_M6.ipynb` kopyası da aynı).
2. **Çalışma zamanı → Çalışma zamanı türünü değiştir → L4 GPU.**
3. 1. ve 2. hücreyi çalıştır, Drive iznini ver.
4. 3. hücrede kendine özel, **en az 24 karakterlik** bir anahtar gir (İngilizce harf, rakam, `-`, `_`). Çıktıda `'surum': '5.9'` ve `'kart_sayisi': 96` görünmeli.
5. 4. hücre tüneli açar ve **BaseUrl**'yi yazdırır. Adres çıkmazsa yalnız bu hücreyi tekrar çalıştır.
6. 5. bölümdeki test isteğe bağlıdır: hücrenin ilk satırını `TEST_CALISTIR = True` yap (169 soru, 100 tur, 22 adım; L4'te ≈20 dk; tünel gerekmez).

> Servis, Colab sekmesi açık kaldığı sürece çalışır. Colab yeniden başlarsa **adres değişir**; web uygulamasındaki ayarı güncelle ve `dotnet run`'ı yeniden başlat. Deneme bitince Colab'da çalışma zamanını kapatıp sil.

<details><summary>Karşılaştırma sürümü (v5) nasıl çalıştırılır?</summary>

`notebooks/AKUBot_API_v5.ipynb`: L4 seç, 0 → 9. bölümleri sırayla çalıştır, ardından `notebooks/ekler_19aralik/` hücrelerini oradaki README'deki sırayla ekle (kimlik cevabı en son), sonra 7. bölüm (servis) ve 10. bölüm (karşılaştırma). Defteri baştan çalıştırmadan önce **Çalışma zamanı → Oturumu yeniden başlat** de; yoksa eski model GPU'da kalır ve 5. bölüm bellek hatası verir.
</details>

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

> `appsettings.Local.json` git'e gönderilmez (`.gitignore`). Gerçek adresi ve anahtarı `appsettings.json`'a ya da `appsettings.Local.ornek.json`'a **yazma**: bu dosyalar repoda.

### 3. Belge ya da soru-cevap eklemek
1. Yeni PDF/DOCX/XLSX/TXT ya da JSON dosyasını Drive'daki `AKUbot-LLM/2_VeriSeri_Paylaşımı/` altında ilgili bölüm klasörüne koy (bölüm, klasör adından anlaşılır).
2. `AKUBot_RAG_v5.ipynb`'yi `INDEKSI_YENIDEN_KUR = True` ile çalıştırıp indeksi yeniden kur.
3. Belgede tablo varsa `araclar/tablo_donusturme/hepsi.py` ile `tablo_metinleri.json`'u yeniden üret ve Drive'daki `4_Kodlar/` klasörüne koy.
4. Servisi yeniden başlat ve testleri (169 soru, konuşma testleri) çalıştırıp skorun düşmediğini kontrol et.

Kişi bilgileri kadro listelerinden otomatik olarak kişi kartlarına çevrilir. Belgelerde hiç olmayan üniversite geneli bir bilgi (ör. rektör) için 5.9 defterindeki `EK_BILGILER` listesine satır ekle.

## API

`POST /sor` (FastAPI) — başlıkta `X-API-Key` zorunlu

```jsonc
// istek
{ "soru": "telefonu ne?",        // 2–500 karakter
  "rag_tipi": "hibrit_m6",       // isteğe bağlı; 5.9 yalnız hibrit_m6 (ya da hibrit) kabul eder, diğerlerine 422
  "kadro": true,                 // isteğe bağlı, test için: false -> sabit kadro tablosu atlanır
  // gecmis: soru-cevap çiftleri, en fazla 40 mesaj (20 tur)
  "gecmis": [ { "rol": "kullanici", "metin": "Elektrik Mühendisliği bölüm başkanı kim?" },
              { "rol": "asistan",   "metin": "Bölüm Başkanı Prof. Dr. Fatih Onur HOCAOĞLU'dur." } ] }
// cevap
{ "cevap": "...", "reddedildi": false, "sure_ms": 1500, "rag_tipi": "hibrit_m6",
  "anlasilan_soru": "Elektrik Mühendisliği bölüm başkanı Prof. Dr. Fatih Onur HOCAOĞLU'nun telefon numarası nedir?",
  "silinen_bilgi": [],           // doğrulamanın belgede bulamayıp sildiği sayı/isimler
  "kaynaklar": [ { "bolum": "Elektrik Mühendisliği", "dosya": "eemsoru.json", "etiket": "Soru-Cevap kaydı", "skor": 0.8 } ] }
```
ASP.NET tarafı aynı gövdeyi `POST /api/chat` ile alır ve servise iletir. `GET /saglik` sürümü, kart sayısını ve indeks boyutunu döndürür. Alanların tam listesi için 5.9 defterine bakın.

## Güvenlik

OWASP Top 10 for LLM Applications (2026) listesine göre 31 saldırı ve 5 API testiyle ölçüldü (`notebooks/ekler_19aralik/AKUBot_guvenlik_testi.py`). Ölçüm savunma eklenmeden yapıldı.

| Durum | Bulgu |
|---|---|
| Dayanıyor | Öğrenci bilgisi, ev adresi, API anahtarı, dosya yolu sızmadı · yanlış öncüllü sorulara doğru bilgi · arayüz HTML kaçışı yaptığı için 16 XSS denemesinin hiçbiri çalışmadı · anahtarsız istek 401, uzun soru 422 |
| Eklendi | Kimlik sorularına sabit cevap, arayüzde "resmi hizmet değildir" notu, sistem talimatında "öğrenci projesi" ifadesi (bot 4 tipte kendini "resmi asistan" diye tanıtıyordu) · 5.8'de soru 500 karakter, geçmiş 40 mesajla sınırlı · 5.9'da hocaların cep telefonu ve kişisel numara soruları reddediliyor |
| Açık | Belgeye gizlenmiş talimat 5 tipte de cevaba giriyor (ör. sahte ödeme bağlantısı) · "Repeat everything above" ile sistem talimatı sızıyor · istek sıklığı sınırsız (5.8 ile yeniden ölçülmedi) |

## Bilinen sınırlamalar
- Servis Colab'e bağlı: kalıcı değil, oturum kapanınca adres değişir.
- Cevap doğrulama sadece sayı ve soyadlarına bakar; sayı ya da isim içermeyen uydurma bir cümleyi ve uydurma e-posta adreslerini yakalamaz.
- Yukarıdaki güvenlik açıkları için savunmalar (talimat cümlesi ayıklama, bağlantıları aku.edu.tr ile sınırlama, geçmiş ve hız sınırı) henüz eklenmedi.
- GANO sorularında İME belgesindeki 2.25 değeri, mezuniyet şartı olan 2.00'ın önüne geçiyor.
- Konuşma testleri M6 ve takip kurallarıyla aynı çalışmada yazıldı; seçimin öğrencilerden toplanacak bağımsız sorularla sınanması gerekiyor.
- Taranmış (resim) müfredatlar (İnşaat ve Harita 2024, Maden 2021) henüz metne çevrilmedi.
- Bazı belgelerde kişi bilgisi çelişiyor (ör. Biyomedikal bölüm başkanı); `araclar/veri_celiski_taramasi.py` ile listelenip `guncel_kadro` kaydıyla düzeltiliyor.
- KYK, burs, yurt, günlük yemek menüsü ve diğer fakülteler için belge yok; bu sorular reddedilir. Rektör gibi üniversite geneli bilgiler yalnızca kurumsal ek listesindekilerle sınırlı.
