# =====================================================================================================
# KİŞİ KARTLARI + TAKİP DÜZELTMESİ 2 (Erol, 19 Aralık 2026)
# Yeri: takip düzeltmesi hücresinin (AKUBot_takip_duzeltme.py) ALTINA, 7. bölümden önce yeni bir kod hücresi.
#
# Sorun (konuşma testi, K2-3): "hilal kartal hocanın odası kaç" -> 5 tipin hiçbiri 123 diyemedi (1113/1117/1226).
#   1) VERİ: "akademik kadro.txt" bir kişi listesi; 700 karakterlik parçalara bölününce parçanın başında ÖNCEKİ
#      kişinin "Ofis No / E-mail" satırları kalıyor. Model hangi numaranın kime ait olduğunu karıştırıyor.
#   2) TAKİP: soruda isim olduğu halde "hocanın" gönderme kelimesi sayılıyor; soru yeniden yazılırken model
#      unvanı uyduruyor ("Dr. Öğr. Üyesi Hilal Kartal" – doğrusu Arş. Gör.).
# Çözüm:
#   1) Kadro listeleri kişi kişi ayrılır; her kişi için tek parçalık "kişi kartı" (unvan, bölüm, görev, oda,
#      dahili, e-posta, araştırma alanı) indekse eklenir. Kaynak adı kisi_kartlari.json -> "Soru-Cevap kaydı" etiketi.
#   2) İsim + sadece "hocanın/hocaya/hocası" varsa soru yeniden yazılmaz; yeniden yazmada kullanıcının
#      söylemediği unvan isimden önce eklenirse silinir.
# Kodu ve talimatı değiştirmez; sadece veri ekler ve takip kuralını daraltır. Tekrar çalıştırılabilir: önceki kartları silip yeniden ekler.
# =====================================================================================================
import re, faiss, numpy as np
from rank_bm25 import BM25Okapi

_UNV = (r"(?:Prof\.\s*Dr\.|Doç\.\s*Dr\.|Dr\.\s*Öğr(?:etim)?\.?\s*Üyesi|Öğr(?:etim)?\.?\s*Gör(?:evlisi)?\.?(?:\s*Dr\.)?|"
        r"Öğr\.\s*Grv\.(?:\s*Dr\.)?|Arş(?:tırma)?\.?\s*Gör(?:evlisi)?\.?(?:\s*Dr\.)?|Arş\.\s*Grv\.(?:\s*Dr\.)?)")
_KISI_RE = re.compile(rf"({_UNV})\s+((?:[A-ZÇĞİÖŞÜ][a-zçğıöşü]+\s+){{1,3}})([A-ZÇĞİÖŞÜ]{{2,}}(?:[ -][A-ZÇĞİÖŞÜ]{{2,}})*)")
_ALAN = re.compile(r"^(Ofis|Dahili|E-?mail|E-?posta|Araştırma Alan|Akademik CV|:)")

def _unvan_kisalt(u):
    u = re.sub(r"\s+", " ", u)
    return (u.replace("Öğretim Üyesi", "Öğr. Üyesi").replace("Öğretim Görevlisi", "Öğr. Gör.")
             .replace("Araştırma Görevlisi", "Arş. Gör."))

def _kadro_metinleri():
    """Kadro listesi içeren belgelerin parçalarını sırasıyla birleştirir (kaynak + bölüm başına bir metin)."""
    gruplar = {}
    for p in PARCALAR:
        k = katla(p["kaynak"])
        if "kadro" in k and not k.endswith(".json") and "kisi_kart" not in k:
            gruplar.setdefault((p["kaynak"], p.get("bolum")), []).append(p)
    return {g: "\n".join(x["metin"] for x in sorted(ps, key=lambda x: x["_i"])) for g, ps in gruplar.items()}

def _bolum_esle(satir, varsayilan):
    if not satir:
        return varsayilan
    b = sorudaki_bolum(satir)
    if b:
        return b
    for v in BOLUMLER.values():                    # "Mal.bil.ve Müh. Bölümü" -> Malzeme ...
        if katla(v)[:3] == katla(satir)[:3]:
            return v
    return varsayilan

def _kisi_blogu(blok, onceki_satir):
    """Bir kişinin bloğu: isimden sonra 'Akademik CV'ye kadar. Alanlar sadece bu bloktan okunur."""
    kes = re.search(r"Akademik CV", blok)
    blok = blok[:kes.start()] if kes else blok[:500]
    satirlar = [x.strip() for x in blok.splitlines() if x.strip()]
    if satirlar and re.fullmatch(r"[A-ZÇĞİÖŞÜ ]{3,}", satirlar[0]):
        return None                                # bozuk giriş: isimden sonra başka bir soyad satırı
    gorev, bolum_satir = [], None
    for x in satirlar:
        if _ALAN.match(x):
            continue
        if re.search(r"Bölümü\b", x):
            bolum_satir = x
        elif len(x) < 80:
            gorev.append(x)
    if onceki_satir and onceki_satir.endswith("Anabilim Dalı"):
        gorev = [f"{onceki_satir} Başkanı" if g == "Anabilim Dalı Başkanı" else g for g in gorev]
    ofis = re.search(r"Ofis\s*(?:No)?\s*:\s*([0-9]{2,5}[A-Za-z]?)", blok)
    dah = re.search(r"Dahili(?:\s*Telefon)?\s*:\s*((?:0?\s*272\s*)?[0-9][0-9 ]{3,}[0-9])", blok) or \
          re.search(r"^\s*:\s*(0?\s*272[0-9 ]{6,}[0-9])\s*$", blok, re.M)
    mail = re.search(r"[\w.\-]+@[\w\-]+\.[\w.\-]*\w", blok)
    alan = re.search(r"Araştırma Alanları\s*:\s*(.+)", blok, re.S)
    return {"ofis": ofis.group(1) if ofis else None,
            "dahili": re.sub(r"\s+", " ", dah.group(1)).strip() if dah else None,
            "eposta": mail.group(0) if mail else None,
            "alan": re.sub(r"\s+", " ", alan.group(1)).strip(" .") if alan else None,
            "gorev": gorev, "bolum_satir": bolum_satir}

def kisi_kartlari_cikar():
    kisiler, atlanan = {}, 0
    for (kaynak, bolum), metin in _kadro_metinleri().items():
        eslesmeler = list(_KISI_RE.finditer(metin))
        for j, m in enumerate(eslesmeler):
            son = eslesmeler[j + 1].start() if j + 1 < len(eslesmeler) else len(metin)
            onceki = [x.strip() for x in metin[:m.start()].splitlines() if x.strip()]
            a = _kisi_blogu(metin[m.end():son], onceki[-1] if onceki else "")
            if a is None:
                atlanan += 1; continue
            ad = m.group(2).strip(); soyad = m.group(3).strip()
            b = _bolum_esle(a["bolum_satir"], bolum)
            anahtar = katla(f"{ad} {soyad}")
            e = kisiler.setdefault(anahtar, {"unvan": _unvan_kisalt(m.group(1)), "ad": ad, "soyad": soyad,
                                             "bolum": b, "gorev": [], "ofis": None, "dahili": None, "eposta": None, "alan": None})
            if e["bolum"] not in BOLUMLER.values() and b in BOLUMLER.values():
                e["bolum"] = b
            for k in ("ofis", "dahili", "eposta", "alan"):
                e[k] = e[k] or a[k]
            e["gorev"] += [g for g in a["gorev"] if g not in e["gorev"]]
    print(f"(bozuk olduğu için atlanan giriş: {atlanan})")
    return kisiler

def kart_metni(k):
    ad = f"{k['unvan']} {k['ad']} {k['soyad']}"
    bilgi = [f"{ad}, {k['bolum']}" + (f" ({', '.join(k['gorev'])})" if k["gorev"] else "") + "."]
    if k["ofis"]:   bilgi.append(f"Ofis (oda) numarası: {k['ofis']}.")
    if k["dahili"]: bilgi.append(f"Dahili telefon: {k['dahili']}.")
    if k["eposta"]: bilgi.append(f"E-posta (e-mail): {k['eposta']}.")
    if k["alan"]:   bilgi.append(f"Araştırma alanları: {k['alan']}.")
    return (f"Soru: {k['ad']} {k['soyad'].title()} hoca kimdir, odası nerede, telefonu ve e-postası nedir?\n"
            f"Cevap: {' '.join(bilgi)}")

KISILER = kisi_kartlari_cikar()
kartlar = [k for k in KISILER.values() if k["ofis"] or k["eposta"] or k["dahili"]]
print(f"Kadro listelerinden {len(KISILER)} kişi bulundu, {len(kartlar)} kişi için kart oluşturuldu.")
for _aranan in ["hilal kartal cokal", "kerem gencer", "ali kemal ay", "naim karasekreter", "saliha cifci", "atilla evcin"]:
    for k in kartlar:
        if katla(f"{k['ad']} {k['soyad']}") == _aranan:
            print("  ", kart_metni(k).split("\n")[1][:230])
from collections import Counter
for _alan in ("dahili", "ofis", "eposta"):
    _tekrar = {v: [f"{k['ad']} {k['soyad']}" for k in kartlar if k[_alan] == v] for v, n in Counter(k[_alan] for k in kartlar if k[_alan]).items() if n > 1}
    if _tekrar:
        print(f"  KONTROL – aynı {_alan} birden çok kişide:", _tekrar)

# Önceki çalıştırmadan kalan kartlar varsa önce onları çıkar (hücre tekrar çalıştırılabilir)
tut = [i for i, p in enumerate(PARCALAR) if p["kaynak"] != "kisi_kartlari.json"]
vek = indeks.reconstruct_n(0, indeks.ntotal)[tut]
eski_sayi = len(PARCALAR) - len(tut)
PARCALAR = [PARCALAR[i] for i in tut]
yeniler = [{**{k: None for k in PARCALAR[0]}, "kaynak": "kisi_kartlari.json", "bolum": k["bolum"],
            "metin": kart_metni(k)} for k in kartlar]
yeni = faiss.IndexFlatIP(vek.shape[1])
yeni.add(np.ascontiguousarray(vek))
yeni.add(np.ascontiguousarray(gomme([p["metin"] for p in yeniler]), dtype="float32"))
PARCALAR = PARCALAR + yeniler
for i, p in enumerate(PARCALAR):
    p["_i"] = i
indeks = yeni
bm25 = BM25Okapi([tokenlar(f"{p['bolum']} {p['metin']}") for p in PARCALAR])
assert indeks.ntotal == len(PARCALAR)
KISI_KARTLARI_EKLENDI = True
print(f"İndeks: {len(PARCALAR)} parça (eski {eski_sayi} kart çıkarıldı, {len(yeniler)} kart eklendi)")
# takip katmanının ad/soyad listesine kartlardaki isimleri de ekle (ör. ÇOKAL)
for k in kartlar:
    AD_KUMESI.update(a for a in (katla(x) for x in k["ad"].split()) if len(a) >= 3 and a not in _AD_DEGIL)
    SOYAD_KUMESI.update(x for x in (katla(y) for y in re.split(r"[ -]", k["soyad"])) if len(x) >= 4 and x not in _AD_DEGIL)

# ---------- Takip düzeltmesi 2 ----------
HOCA_KELIMELERI = {"hocanın", "hocaya", "hocası", "hocam", "hocamın", "hocamız", "hocamızın", "kendisi", "kendisinin"}
_UNV_RE = re.compile(_UNV)

def _unvan_temizle(tam, acik, kisiler):
    """Kullanıcının söylemediği unvan, kullanıcının verdiği ismin hemen önüne eklendiyse silinir."""
    if _UNV_RE.search(acik):
        return tam
    def degistir(m):
        sonraki = katla(tam[m.end():m.end() + 40])
        return "" if any(sonraki.lstrip().startswith(k) for k in kisiler) else m.group(0)
    return re.sub(_UNV + r"\s+", degistir, tam).strip()

_bagimsiz_soru_v531 = globals().get("_bagimsiz_soru_v531", bagimsiz_soru)
def bagimsiz_soru(soru, gecmis):
    acik = kisaltma_ac(soru)
    kisiler = sorudaki_kisiler(acik)
    gonderme = set(re.findall(r"\w+", kucuk(acik))) & GONDERME_KELIMELERI
    if gecmis and kisiler and gonderme <= HOCA_KELIMELERI:
        return acik                       # "hilal kartal hocanın odası": 'hocanın' adı verilen kişiyi gösteriyor
    tam = _bagimsiz_soru_v531(soru, gecmis)
    return _unvan_temizle(tam, acik, kisiler) if kisiler and tam != acik else tam


# ---------- Takip düzeltmesi 3: "en son konuşulan kişi" ----------
# Model takip sorusunu yeniden yazarken bazen daha önceki bir kişiyi seçiyor
# (Naim -> Hilal -> "e-posta adresi" sorusu Naim'e gidiyordu). Kural: yeniden yazılan soruda bir kişi
# varsa, bu kişi kullanıcının en son adını verdiği kişi olmalı; değilse kişi düzeltilir.
def _mesaj(m):
    return (getattr(m, "rol", None) or (m.get("rol") if isinstance(m, dict) else None),
            getattr(m, "metin", None) or (m.get("metin") if isinstance(m, dict) else ""))

def son_kisi(gecmis):
    """Geçmişte kullanıcının adını verdiği en son kişi: (isim kelimeleri, kartta yazan tam ad)."""
    for m in reversed(gecmis[-GECMIS_SINIRI:]):
        rol, metin = _mesaj(m)
        if rol != "kullanici":
            continue
        k = sorudaki_kisiler(kisaltma_ac(metin))
        if k:
            for kart in KISILER.values():
                adlar = set(katla(f"{kart['ad']} {kart['soyad']}").replace("-", " ").split())
                if k <= adlar:
                    return k, f"{kart['ad']} {kart['soyad']}"
            return k, None
    return set(), None

_bagimsiz_soru_v532 = globals().get("_bagimsiz_soru_v532", bagimsiz_soru)
def bagimsiz_soru(soru, gecmis):
    tam = _bagimsiz_soru_v532(soru, gecmis)
    acik = kisaltma_ac(soru)
    if not gecmis or sorudaki_kisiler(acik):
        return tam                                  # kullanıcı kişiyi kendisi söyledi
    yazilan = sorudaki_kisiler(tam)
    beklenen, tam_ad = son_kisi(gecmis)
    if yazilan and beklenen and not (yazilan & beklenen) and tam_ad:
        return f"{tam_ad} {acik}"                   # ör. "Hilal KARTAL ÇOKAL e-posta adresi"
    return tam

# ---------- Kontrol ----------
if "puan_metni" not in globals():                  # 9. bölümde tanımlanıyor; bu hücre ondan önce de çalışabilsin
    def puan_metni(s):
        return re.sub(r"(?<=\d)[\s.,]+(?=\d)", "", katla(s))
print("\nKontrol (hibrit):")
SORULAR = [("hilal kartal hocanın odası kaç", "123"), ("hilal kartal hocanın e-postası", "hkartal"),
           ("ali kemal ay odası", "201"), ("kerem gencer e-mail", "kgencer"), ("naim karasekreter dahili", "2348")]
for _s, _b in SORULAR:
    with GPU_KILIDI:
        _c, _bl, _ = cevapla(bagimsiz_soru(_s, []), "hibrit")
    print(f"  {'OK ' if puan_metni(_b) in puan_metni(_c) else 'YOK'} {_s!r:38} -> {_c[:110]!r}")
print("\nKonuşma (K2):")
_gecmis = []
for _s, _b in [("naim karasekreter kimdir", "karasekreter"), ("maili ne", "karasekreter@"),
               ("hilal kartal hocanın odası kaç", "123"), ("e-posta adresi", "hkartal"),
               ("kerem gencer kimdir", "gencer"), ("odası kaç", "1226"), ("peki telefonu", "2372")]:
    with GPU_KILIDI:
        _tam = bagimsiz_soru(_s, _gecmis); _c, _, _ = cevapla(_tam, "hibrit")
    print(f"  {'OK ' if puan_metni(_b) in puan_metni(_c) else 'YOK'} {_s!r:34} | anlaşılan: {_tam[:60]!r}\n  {'':38} | {_c[:110]!r}")
    _gecmis += [GecmisMesaj(rol="kullanici", metin=_s), GecmisMesaj(rol="asistan", metin=_c)]
