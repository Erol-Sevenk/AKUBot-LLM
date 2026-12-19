# =====================================================================================================
# v5.3 – TAKİP SORUSU DÜZELTMESİ: "yeni bir kişiyi soran kısa soru" takip sorusu sanılmasın
# Yeri: "6d. v5" kod hücresinin (ve varsa Hücre B'nin) ALTINA yeni bir kod hücresi.
#
# Sorun: takip_sorusu_mu() 4 kelime ve daha kısa her soruyu takip sorusu sayıyor.
#   "ali kemal hoca kimdir" = 4 kelime  ->  takip sorusu sanılıyor  ->  model önceki konuşmaya bakıp soruyu
#   yeniden yazıyor (ör. Kerem GENCER'i ya da "Bilgisayar Mühendisliği"ni ekliyor)  ->  arama/bölüm filtresi
#   yanlış parçaları getiriyor  ->  cevap gelmiyor. İlk soru olarak sorulunca geçmiş olmadığı için sorun yok.
#   Bağlam penceresi değil: geçmişten en fazla 6 mesaj x 400 karakter gidiyor, model 32K token alabiliyor.
#
# 19 Aralık teşhisi (Colab, hibrit):
#   - "ali kemal hoca kimdir" takip sanıldı; model soruyu yeniden yazmak yerine CEVAP CÜMLESİ uydurdu
#     ("Ali Kemal Hoca, Bilgisayar Mühendisliği Bölümü'nden bir akademisyendir.") ve arama bununla yapıldı.
#   - "e-maili nedir" doğru tamamlandı ama model "e-mail"i "e-posta"ya çevirdi; belgelerde "E-mail:" yazdığı için
#     BM25 Kerem GENCER'in e-posta parçasını bulamadı ("e-mail" yazınca buluyor: kgencer@aku.edu.tr).
#
# Çözüm (istem DEĞİŞMİYOR, sadece hangi sorunun yeniden yazılacağı değişiyor):
#   1) Soru belgelerde geçen bir kişi adı içeriyorsa ve "o, onun, peki, ya..." gibi gönderme kelimesi yoksa
#      kendi başına anlaşılır kabul edilir, yeniden yazılmaz.
#   2) Gönderme kelimesi varsa ("peki ya Ali Kemal hoca?") yine yeniden yazılır, ama yeniden yazılan soru
#      kullanıcının verdiği adı düşürür ya da geçmişten başka bir kişiyi eklerse orijinal soru kullanılır.
#   3) Yeniden yazılan metin soru değil de cevap cümlesiyse orijinal soru kullanılır.
#   4) Eş anlam katmanına e-posta <-> e-mail eklenir (belgelerde "E-mail:" geçiyor).
# =====================================================================================================
import re

# ---------- Belgelerden kişi adları (unvan + Ad [Ad] SOYAD) ----------
_UNVAN = r"(?:Prof\.|Doç\.|Dr\.|Arş\.|Öğr\.|Gör\.|Grv\.)(?:\s*(?:Prof\.|Doç\.|Dr\.|Arş\.|Öğr\.|Gör\.|Grv\.|Üyesi|Görevlisi))*\s+"
_KISI = re.compile(_UNVAN + r"((?:[A-ZÇĞİÖŞÜ][a-zçğıöşü]+\s+){1,3})([A-ZÇĞİÖŞÜ]{3,}(?:-[A-ZÇĞİÖŞÜ]+)?)")
# Ad olarak da kullanılan ama soruda sıradan kelime olarak geçebilecekler (ör. "onur belgesi")
_AD_DEGIL = {"onur", "umut", "baris", "kader", "nur", "can", "deniz", "su", "ay", "gul", "yildiz", "bahar", "huzur",
             "sevgi", "ozgur", "hayat", "ilk", "son", "dogan", "akademik", "bilgi", "ders", "yaz", "kis", "guz",
             "mert", "cesur", "tek", "veli", "sinav", "devam", "ilker"}

AD_KUMESI, SOYAD_KUMESI = set(), set()
for _p in PARCALAR:
    for _m in _KISI.finditer(_p["metin"]):
        for _ad in _m.group(1).split():
            AD_KUMESI.add(katla(_ad))
        SOYAD_KUMESI.add(katla(_m.group(2)))
AD_KUMESI = {a for a in AD_KUMESI if len(a) >= 3} - _AD_DEGIL
SOYAD_KUMESI = {s for s in SOYAD_KUMESI if len(s) >= 4} - _AD_DEGIL
_BOLUM_KELIMELERI = {katla(k) for b in BOLUMLER.values() for k in b.split()}
AD_KUMESI -= _BOLUM_KELIMELERI
SOYAD_KUMESI -= _BOLUM_KELIMELERI
print(f"Kişi adı listesi: {len(AD_KUMESI)} ad, {len(SOYAD_KUMESI)} soyad")

def sorudaki_kisiler(soru):
    """Soruda geçen ad/soyad kelimeleri. Tek bir ad, ancak yanında başka bir ad, 'hoca' ya da 'kim' varsa sayılır."""
    k = re.findall(r"\w+", katla(soru))
    soyad = {w for w in k if w in SOYAD_KUMESI}
    ad = {w for w in k if w in AD_KUMESI}
    ipucu = any(w.startswith(("hoca", "kim")) for w in k)
    if soyad or len(ad) >= 2 or (ad and ipucu):
        return soyad | ad
    return set()

def gonderme_var(soru):
    return any(w in GONDERME_KELIMELERI for w in re.findall(r"\w+", kucuk(soru)))

_SORU_KALIBI = re.compile(r"\?|\b(kim|kimdir|kimler|ne|nedir|neler|nerede|neresi|nereye|kaç|kaçta|hangi|hangisi|nasıl|"
                         r"niçin|neden|mı|mi|mu|mü|mıdır|midir|mudur|müdür|var mı|ne zaman)\b", re.IGNORECASE)
def soru_mu(metin):
    """Cevap cümlesi ('...akademisyendir.') değil, gerçekten bir soru mu?"""
    return bool(_SORU_KALIBI.search(kucuk(metin)))

_bagimsiz_soru_v52 = globals().get("_bagimsiz_soru_v52", bagimsiz_soru)
def bagimsiz_soru(soru, gecmis):
    acik = kisaltma_ac(soru)
    kisiler = sorudaki_kisiler(acik)
    if gecmis and kisiler and not gonderme_var(acik):
        return acik                                    # yeni bir kişiyi soruyor: geçmişe bakma
    tam = _bagimsiz_soru_v52(soru, gecmis)
    if tam != acik and not soru_mu(tam):
        return acik                                    # model soruyu yazmak yerine cevap uydurdu
    if kisiler and tam != acik:
        tam_k = set(re.findall(r"\w+", katla(tam)))
        gecmis_soyad = {w for m in (gecmis or []) for w in re.findall(r"\w+", katla(m.metin)) if w in SOYAD_KUMESI}
        tasinan = (tam_k & gecmis_soyad) - kisiler        # önceki konuşmadaki kişinin soyadı yeni soruya taşındı mı?
        if not kisiler <= tam_k or tasinan:
            return acik                                # kullanıcının adını düşürdü ya da önceki kişiyi taşıdı
    return tam

# ---------- Eş anlam: e-posta <-> e-mail (belgelerde "E-mail:" yazıyor) ----------
if not any("e-mail" == ek for _, ek in ES_ANLAMLAR):
    ES_ANLAMLAR += [(r"\be-?posta", "e-mail"), (r"\be-?mail|\bmail\b", "e-posta")]
    _ES_DERLI = [(re.compile(d, re.IGNORECASE), ek) for d, ek in ES_ANLAMLAR]
print("Örnek:", es_anlam_ekle("Kerem Gencer'in e-posta adresi nedir?"))

# ---------- Kontrol: Erol'un denediği konuşma, eski ve yeni haliyle ----------
def _konusma_dene(sorular, fonk, tip="hibrit"):
    gecmis, satirlar = [], []
    for s in sorular:
        with GPU_KILIDI:
            tam = fonk(s, gecmis)
            cevap, _, _ = cevapla(tam, tip)
        satirlar.append((s, tam, cevap))
        gecmis += [GecmisMesaj(rol="kullanici", metin=s), GecmisMesaj(rol="asistan", metin=cevap)]
    return satirlar

KONUSMA = ["kerem gencer kimdir", "e-maili nedir", "ali kemal hoca kimdir", "odası nerede", "peki ya naim hoca"]
for ad, fonk in [("ESKİ", _bagimsiz_soru_v52), ("YENİ", bagimsiz_soru)]:
    print(f"\n===== {ad} =====")
    for s, tam, c in _konusma_dene(KONUSMA, fonk):
        print(f"Soru     : {s}\nAnlaşılan: {tam}\nCevap    : {c[:160]}\n")
