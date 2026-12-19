# ===================== Takip düzeltmesi 4: kısa ama kendi başına anlamlı sorular =====================
# Sorun: 4 kelime ve altındaki her soru "takip sorusu" sayılıyordu. Geçmiş varken "rektör kim?",
# "dekan kim?" gibi sorular önceki konuşmayla birleştirilip bozuluyordu
# (ör. "Hilal KARTAL ÇOKAL'ın rektörü kim?" ya da uydurma "Ağrı İli" bağlamı).
# Kural: soruda gönderme kelimesi (o, bu, peki, ya ...) yoksa ve soru, sahibi söylenmemiş bir özellik
# (mail, oda, telefon, kredi ...) sormuyorsa, kendi başına anlamlı bir içerik kelimesi taşıyorsa
# yeniden yazılmaz. "maili ne", "odası kaç", "peki telefonu", "peki ya biyomedikalin" yine takip sayılır.
# Kişi kartları hücresinden SONRA çalıştırın. Tekrar çalıştırılabilir.

SORU_KELIMELERI = {
    "kim", "kimdir", "kimdi", "kimler", "ne", "nedir", "neydi", "neler", "nerede", "neresi", "nereye", "nereden",
    "kaç", "kaçta", "kaçtır", "hangi", "hangisi", "nasıl", "niçin", "neden", "zaman", "mı", "mi", "mu", "mü",
    "mıdır", "midir", "mudur", "müdür", "var", "yok", "acaba", "bir", "şey", "de", "da", "ki", "ile", "ve",
    "lazım", "gerek", "gerekli", "söyler", "misin", "musun", "misiniz", "verir", "verebilir", "bilgi", "hakkında",
    "nedir", "olur", "oluyor", "olan", "nerdedir", "nerde",
}
# Bir şeyin/kişinin özelliği: tek başına sorulduğunda "kimin?" sorusu açıkta kalır -> takip sorusu
OZELLIK_KOKLERI = (
    "mail", "e-mail", "email", "e-posta", "eposta", "posta", "adres", "oda", "ofis", "telefon", "dahili",
    "numara", "cv", "özgeçmiş", "araştırma", "alan", "kredi", "akts", "saat", "kontenjan", "ücret",
    "şart", "koşul", "süre", "sür", "hafta", "gün", "başl", "bit", "tarih", "yeri",
    "cep", "evi", "ikamet", "fiyat", "kaç para", "hoca", "hocası", "başkan", "sekreter", "danışman", "bölüm",
)

def kendi_basina_soru_mu(soru):
    """Geçmişe ihtiyaç duymayan kısa soru mu? ('rektör kim' evet; 'maili ne', 'peki telefonu' hayır)"""
    kel = re.findall(r"[\wçğıöşü-]+", kucuk(soru))
    if not kel or any(k in GONDERME_KELIMELERI for k in kel):
        return False
    icerik = [k for k in kel if k not in SORU_KELIMELERI and len(k) >= 3]
    if not icerik:
        return False                                   # "ne zaman", "kaç tane" -> neyin?
    koklar = tuple(katla(o) for o in OZELLIK_KOKLERI)
    if all(katla(k).startswith(koklar) for k in icerik) \
            and not sorudaki_bolum(soru) and not sorudaki_kisiler(kisaltma_ac(soru)):
        return False                                   # "odası kaç", "kredisi kaç" -> kimin/neyin?
    return True

_bagimsiz_soru_v533 = globals().get("_bagimsiz_soru_v533", bagimsiz_soru)
def bagimsiz_soru(soru, gecmis):
    if gecmis and kendi_basina_soru_mu(soru):
        return kisaltma_ac(soru)                       # kısaltmalar yine açılır, geçmiş eklenmez
    return _bagimsiz_soru_v533(soru, gecmis)


# ---------- "peki ya X?" kalıbı: önceki sorunun öznesi (kişi ya da bölüm) değiştirilir ----------
# Sorun: "bilgisayar bölüm başkanı kim" -> "peki ya biyomedikalin?" modelce "Biyomedikal İnşaat Mühendisliği ..."
# diye yazılıyordu; "odası nerede" -> "peki ya naim hoca" ise "danışmanlığı" sorusuna dönüyordu.
# Kural: soru sadece gönderme kelimesi + yeni bir kişi/bölüm içeriyorsa, kullanıcının bir önceki sorusu alınır,
# içindeki eski kişi/bölüm çıkarılır ve yerine yenisi konur. Model çağrılmaz.
_DOLGU = {"hoca", "hocam", "hocası", "hocanın", "hocamız", "için", "ne", "de", "da", "bölümü", "bölümünün", "bölümün",
          "bölümünde", "mühendisliği", "mühendisliğinin", "müh", "acaba", "o", "olsun"}

def _bolum_kelimesi(k):
    return any(k.startswith(b) for b in BOLUMLER if len(b) >= 4)

def _ozne_degisimi(acik):
    """'peki ya biyomedikalin?' -> ('bolum', 'Biyomedikal Mühendisliği'); 'peki ya naim hoca' -> ('kisi', {...})"""
    kel = re.findall(r"[\wçğıöşü]+", kucuk(acik))
    if not ({"peki", "ya"} & set(kel)):
        return None
    kisiler = sorudaki_kisiler(acik)
    kalan = [k for k in kel if k not in GONDERME_KELIMELERI and k not in _DOLGU
             and katla(k) not in kisiler and not _bolum_kelimesi(k)]
    if kalan:
        return None                                    # "peki ya biyomedikalin staj şartları" -> başka soru
    if kisiler:
        return "kisi", kisiler
    b = sorudaki_bolum(acik)
    return ("bolum", b) if b else None

def _son_kullanici_sorusu(gecmis):
    for m in reversed(gecmis):
        rol, metin = _mesaj(m)
        if rol == "kullanici":
            return metin
    return None

def _ozneyi_cikar(metin):
    kisiler = sorudaki_kisiler(metin)
    kel = re.findall(r"\S+", metin)
    tut = [w for w in kel if katla(re.sub(r"[^\wçğıöşüÇĞİÖŞÜ]", "", w)) not in kisiler
           and not _bolum_kelimesi(kucuk(w)) and kucuk(w).strip("?.,") not in ("mühendisliği", "müh.", "hoca", "hocanın", "hocası")]
    return " ".join(tut)

def _kisi_tam_adi(kisiler, acik):
    for kart in KISILER.values():
        adlar = set(katla(f"{kart['ad']} {kart['soyad']}").replace("-", " ").split())
        if kisiler <= adlar:
            return f"{kart['ad']} {kart['soyad']}"
    return " ".join(w for w in re.findall(r"\w+", acik) if katla(w) in kisiler) + " hoca"

_bagimsiz_soru_v534 = globals().get("_bagimsiz_soru_v534", bagimsiz_soru)
def bagimsiz_soru(soru, gecmis):
    acik = kisaltma_ac(soru)
    degisim = _ozne_degisimi(acik) if gecmis else None
    onceki = _son_kullanici_sorusu(gecmis) if degisim else None
    if degisim and onceki:
        govde = _ozneyi_cikar(kisaltma_ac(onceki)).strip()
        if len(re.findall(r"\w+", govde)) >= 1:
            ozne = degisim[1] if degisim[0] == "bolum" else _kisi_tam_adi(degisim[1], acik)
            return f"{ozne} {govde}"
    return _bagimsiz_soru_v534(soru, gecmis)

# ---------- Kontrol (model çağırmadan) ----------
print("Kendi başına anlamlı mı?")
for s, beklenen in [("rektör kim?", True), ("dekan kim", True), ("yemekhane nerede", True), ("staj ne zaman", True),
                    ("bilgisayar bölüm başkanı kim", True), ("ime nedir", True),
                    ("maili ne", False), ("odası kaç", False), ("peki telefonu", False), ("e-posta adresi", False),
                    ("peki ya biyomedikalin?", False), ("ne zaman", False), ("kredisi kaç", False),
                    ("onun odası", False), ("bölüm başkanı kim", False),
                    ("harç ücreti ne kadar", True), ("staj şartları neler", True), ("kütüphane kaçta kapanıyor", True),
                    ("cep telefonu kaç", False), ("kaç hafta sürüyor", False), ("ne zaman başlıyor", False),
                    ("cep telefonu sınavda yasak mı", True), ("yaz okulu kaç hafta sürüyor", True)]:
    sonuc = kendi_basina_soru_mu(s)
    print(f"  {'OK ' if sonuc == beklenen else 'YOK'} {s!r:34} -> {'kendi başına' if sonuc else 'takip'}")

print("\n'peki ya' kalıbı:")
for _onceki, _s in [("bilgisayar bölüm başkanı kim", "peki ya biyomedikalin?"), ("odası nerede", "peki ya naim hoca"),
                    ("kerem gencer kimdir", "peki ya hilal kartal hoca"), ("staj ne zaman", "peki ya bilgisayar için")]:
    _g = [GecmisMesaj(rol="kullanici", metin=_onceki), GecmisMesaj(rol="asistan", metin="...")]
    print(f"  {_onceki!r:32} + {_s!r:28} -> {bagimsiz_soru(_s, _g)!r}")

# ---------- Kontrol (konuşma) ----------
print("\nKonuşma:")
_gecmis = []
for _s in ["kerem gencer kimdir", "evi nerede", "cep telefonu kaç", "bilgisayar bölüm başkanı kim", "peki ya biyomedikalin?", "dekan kim"]:
    with GPU_KILIDI:
        _tam = bagimsiz_soru(_s, _gecmis); _c, _bl, _ = cevapla(_tam, "hibrit")
    print(f"  {_s!r:34} | anlaşılan: {_tam[:60]!r}\n  {'':34} | {_c[:120]!r}")
    print(f"  {'':34} | kaynaklar: {[b['kaynak'][:40] for b in _bl[:3]]}")
    _gecmis += [GecmisMesaj(rol="kullanici", metin=_s), GecmisMesaj(rol="asistan", metin=_c)]

# ===================== "Kim" sorularında isim kontrolü =====================
# Sorun: belgelerde cevabı olmayan "rektör kim?" sorusuna model yönetmelikteki
# "Bu Yönetmelik hükümlerini ... Rektörü yürütür" cümlesinden "Rektörü yetkilidir" gibi anlamsız bir cevap kuruyor.
# Kural: "... kim?" sorusunun cevabında bir kişi adı (unvan ya da BÜYÜK HARFLİ soyad) yoksa
# cevap uydurmak yerine "belgelerde yok" denir.
_KIM_SORUSU = re.compile(r"\bkim(dir|di|ler|lerdir)?\b")
_ISIM_VAR = re.compile(_UNV + r"|\b[A-ZÇĞİÖŞÜ]{3,}(?:\s+[A-ZÇĞİÖŞÜ]{3,})?\b")
_BILGI_YOK = ("bulunamadı", "bulamadım", "bilgi yok", "yer almıyor", "bulunmuyor", "bilgim yok", "bulunmamaktadır",
              "net bir bilgi", "yer almamaktadır", "bilgi bulunma")
# Sadece bir GÖREVİN sahibini soran sorularda çalışır ("rektör kim", "bölüm başkanı kim").
# "yemek listesini kim hazırlıyor" (cevap: gıda mühendisi) ya da "konser verecek sanatçı kim" gibi sorulara dokunmaz.
_GOREV_KELIMELERI = ("rektör", "dekan", "başkan", "müdür", "yardımcı", "sekreter", "danışman", "koordinatör",
                     "sorumlu", "temsilci", "hoca", "öğretim üye", "araştırma görevli", "komisyon", "kurul üye")
# Uydurma yerine sistemin standart "bilgi yok" cevabı verilir (testlerdeki RED puanlamasıyla da uyumlu).
KIM_YOK_CEVABI = globals().get("RED_CEVABI", "Bu konu hakkında güncel yönergelerde veya sistemimde net bir bilgi bulunmamaktadır.")

def _isim_iceriyor(cevap):
    temiz = re.sub(r"\b(AKÜ|AKÜBot|ÖİDB|İME|AKTS|GNO|YÖK|OBS|ECTS|URL|PDF)\b", "", cevap)
    if _ISIM_VAR.search(temiz) or re.search(r"\b(prof|doç|dr)\.", kucuk(cevap)):
        return True
    k = set(re.findall(r"\w+", katla(cevap)))
    return bool(k & SOYAD_KUMESI)                    # "Dekanımız İsmail Zorluer'dir" gibi başlık harfli isimler

_cevapla_v6 = globals().get("_cevapla_v6", cevapla)
def cevapla(soru, rag_tipi=None, lora=None):
    cevap, belgeler, bilgi = _cevapla_v6(soru, rag_tipi, lora)
    if _KIM_SORUSU.search(kucuk(soru)) and any(g in kucuk(soru) for g in _GOREV_KELIMELERI) \
            and not _isim_iceriyor(cevap) \
            and not any(k in kucuk(cevap) for k in _BILGI_YOK) and bilgi.get("yol") != "kimlik (sabit cevap)":
        bilgi = {**bilgi, "yol": "kim kontrolü (isim yok)", "eski_cevap": cevap}
        return KIM_YOK_CEVABI, [], bilgi
    return cevap, belgeler, bilgi

print("\n'Kim' kontrolü:")
for _s, _beklenen in [("rektör kim?", "KARAKAŞ|net bir bilgi"), ("dekan kim", "ZORLUER"),
                      ("yemekhanenin aylık yemek listesini kim hazırlıyor", "gıda mühendis"),
                      ("bilgisayar mühendisliği bölüm başkanı kim", "KARASEKRETER")]:
    with GPU_KILIDI:
        _c, _, _b = cevapla(bagimsiz_soru(_s, []), "hibrit")
    print(f"  {'OK ' if any(x in _c for x in _beklenen.split('|')) else 'YOK'} {_s!r:42} -> {_c[:100]!r}  [{_b.get('yol', '')}]")
