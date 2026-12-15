# ===== Veri çelişkisi taraması (modelsiz, birkaç saniye sürer; hiçbir şeyi değiştirmez) =====
# Tüm parçalarda "görev -> kişi" ve "kişi -> oda" bilgisini çıkarır; aynı görev için farklı kişi
# ya da aynı kişi için farklı oda geçen yerleri listeler. Sonuçlar elle kontrol edilmeli (bazıları yanlış alarm olabilir).
import re, collections

_BOLUM_ANAHTAR = {"bilgisayar": "Bilgisayar", "biyomedikal": "Biyomedikal", "elektrik": "Elektrik", "eem": "Elektrik",
                  "gida": "Gıda", "harita": "Harita", "insaat": "İnşaat", "jeoloji": "Jeoloji", "kimya": "Kimya",
                  "maden": "Maden", "malzeme": "Malzeme", "yazilim": "Yazılım"}
_ROLLER = [("bölüm başkan yardımcısı", r"b[oö]l[uü]m ba[sş]kan(?:ı)? yard[ıi]mc[ıi]"),
           ("bölüm başkanı", r"b[oö]l[uü]m ba[sş]kan(?:[ıi]m[ıi]z|[ıi])(?! yard)"),
           ("dekan", r"\bdekan(?:[ıi]m[ıi]z|[ıi])?\b(?! yard| d[ıi][sş][ıi]nda)"),
           ("erasmus koordinatörü", r"erasmus[^.]{0,40}koordinat[oö]r"),
           ("staj komisyonu başkanı", r"staj komisyonu ba[sş]kan"),
           ("intibak komisyonu başkanı", r"intibak komisyonu ba[sş]kan"),
           ("anabilim dalı başkanı", r"anabilim dal[ıi] ba[sş]kan"),
           ("sınıf danışmanı", r"(\d)\.?\s*s[ıi]n[ıi]f[^.]{0,40}dan[ıi][sş]man|dan[ıi][sş]man[^.]{0,40}(\d)\.?\s*s[ıi]n[ıi]f")]
_UNVAN = r"(?:Prof\.|Doç\.|Dr\.|Arş\.)(?:Prof\.|Doç\.|Dr\.|Arş\.|Öğr\.|Gör\.|Grv\.|Üyesi|\s)+(?:\([^)]*\)\s*)?"
_ISIM = re.compile(_UNVAN + r"((?:[A-ZÇĞİÖŞÜ][a-zçğıöşü]+\.?\s+){1,3})([A-ZÇĞİÖŞÜ]{3,}(?:-[A-ZÇĞİÖŞÜ]+)?)")
_ODA = re.compile(r"(?:ofis|oda)[^.\n]{0,25}?(\d{3,4})|(\d{3,4})\s*numaral[ıi]\s*(?:oda|ofis)", re.I)

gorev = collections.defaultdict(lambda: collections.defaultdict(set))
oda = collections.defaultdict(lambda: collections.defaultdict(set))
for p in PARCALAR:
    metin, kaynak = p["metin"], p["kaynak"]
    bolum0 = next((v for k, v in _BOLUM_ANAHTAR.items() if k in katla(p.get("bolum") or "")), "Genel")
    onceki = 0
    for m in _ISIM.finditer(metin):
        once = metin[max(onceki, m.start() - 140):m.start()]
        onceki = m.end()
        sonra = re.split(r"\.\s|\n|;", metin[m.end():m.end() + 90])[0]
        soyad = katla(m.group(2)).upper()
        kisi = f"{m.group(1).strip()} {m.group(2)}"
        bolum = next((v for k, v in _BOLUM_ANAHTAR.items() if k in katla(once + sonra)), bolum0)
        eslesen = [(re.search(pat, once + " @ " + sonra, re.I), ad) for ad, pat in _ROLLER]
        eslesen = [(e, ad) for e, ad in eslesen if e]
        if eslesen:
            e, ad = max(eslesen, key=lambda x: x[0].end())          # isme en yakın görev
            if ad == "sınıf danışmanı":
                ad = f"{[g for g in e.groups() if g][0]}. sınıf danışmanı"
            yer = "Fakülte" if ad == "dekan" else bolum
            gorev[(yer, ad)][soyad].add(kaynak)
        if not DERS_PROGRAMI.search(kaynak):                         # ders programındaki derslik oda değildir
            o = _ODA.search(sonra)
            if o:
                oda[soyad][o.group(1) or o.group(2)].add(kaynak)

print("=== AYNI GÖREV İÇİN FARKLI KİŞİ ===")
for (yer, ad), kisiler in sorted(gorev.items()):
    if len(kisiler) > 1 and ad != "anabilim dalı başkanı":
        print(f"\n[{yer}] {ad}:")
        for s, ks in kisiler.items():
            print(f"   {s:15s} <- {', '.join(sorted(ks))}")
print("\n=== AYNI KİŞİ İÇİN FARKLI ODA ===")
for s, odalar in sorted(oda.items()):
    if len(odalar) > 1:
        print(f"   {s}: " + " | ".join(f"{o} ({', '.join(sorted(k))})" for o, k in odalar.items()))
