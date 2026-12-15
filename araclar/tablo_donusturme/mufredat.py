import subprocess, re
DUZELT = str.maketrans({"Ġ": "İ", "ġ": "Ş", "Ģ": "ş", "\uf0b7": ""})
def satirlar(pdf):
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    return [l.translate(DUZELT).rstrip() for l in t.split("\n")]
YARIYIL = re.compile(r"(yarıyıl|yariyil|YARIYIL|DÖNEM|Dönem|SINIF|Seçmeli|SEÇMELİ).*", re.I)
BASLIK = re.compile(r"(AKTS|KREDİ|Kredi|T\+U|TEO)", re.I)
SAYI = re.compile(r"^[\d.,+]+$")

def mufredat(pdf, bolum, belge):
    cikti = []; baglam = ""; basliklar = None
    for l in satirlar(pdf):
        s = l.strip()
        if not s: continue
        parca = [p.strip() for p in re.split(r"\s{2,}", s) if p.strip()]
        sayilar = [p for p in parca if SAYI.match(p)]
        if BASLIK.search(s) and len(parca) >= 3 and len(sayilar) == 0:
            basliklar = parca; continue
        if len(parca) <= 3 and not sayilar and YARIYIL.search(s) and len(s) < 70:
            baglam = s; continue
        if basliklar and len(sayilar) >= 2 and not re.match(r"(toplam|TOPLAM|Toplam)", s):
            # sağdan hizala: son n parça son n başlığa
            n = min(len(parca), len(basliklar))
            sol = parca[:len(parca) - n + 1] if len(parca) > n else parca[:1]
            esle = list(zip(basliklar[-(n - 1):] if n > 1 else [], parca[-(n - 1):] if n > 1 else []))
            ilk = " ".join(parca[:len(parca) - len(esle)])
            ilk_baslik = " / ".join(basliklar[:len(basliklar) - len(esle)])
            ciftler = [f"{ilk_baslik}: {ilk}"] + [f"{b}: {v}" for b, v in esle]
            cikti.append(f"{bolum} – {belge}" + (f" – {baglam}" if baglam else "") + ": " + "; ".join(ciftler) + ".")
        elif re.match(r"(toplam|TOPLAM|Toplam)", s) and sayilar and baglam:
            cikti.append(f"{bolum} – {belge} – {baglam}: {' '.join(parca)}.")
    return cikti
