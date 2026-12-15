import pdfplumber, re
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
SAAT = re.compile(r"^\d{1,2}[:.]\d{2}$")

def dk(s):
    h, m = re.split(r"[:.]", s); return int(h) * 60 + int(m)
def fmt(t): return f"{t//60:02d}:{t%60:02d}"
def temiz(s): return re.sub(r"\s+", " ", (s or "").replace("\n", " ")).strip()

def ders_hoca(hucre):
    """'Ders\\nHoca' ya da 'Ders (Hoca)' -> (ders, hoca)"""
    satir = [x.strip() for x in (hucre or "").split("\n") if x.strip()]
    if not satir: return "", ""
    metin = " ".join(satir)
    m = re.search(r"\(([^()]*(Dr\.|Prof|Doç|Öğr|Arş)[^()]*)\)", metin)
    if m:
        return temiz(metin[:m.start()]), temiz(m.group(1))
    i = next((k for k, s in enumerate(satir) if re.match(r"(Prof|Doç|Dr|Öğr|Arş)", s)), None)
    if i:
        return temiz(" ".join(satir[:i])), temiz(" ".join(satir[i:]))
    return temiz(metin), ""

def pdf_satirlari(pdf_yolu):
    for p in pdfplumber.open(pdf_yolu).pages:
        for t in p.extract_tables():
            for r in t:
                yield r

def xlsx_satirlari(yol, sayfa=0):
    import openpyxl, datetime
    ws = openpyxl.load_workbook(yol, data_only=True).worksheets[sayfa]
    for r in ws.iter_rows(values_only=True):
        out = []
        for c in r:
            if isinstance(c, datetime.time): c = c.strftime("%H:%M")
            out.append("" if c is None else str(c))
        yield out

def haftalik(kaynak, bolum, sinif_adi=lambda h: h, donem="2026-2027 güz yarıyılı"):
    """GÜN | SAAT | SINIF | YER | ... biçimindeki haftalık ders programını cümlelere çevirir.
    kaynak: pdf yolu ya da satır üreteci."""
    kayit = []   # (gun_idx, sinif, baslangic_dk, ders, hoca, yer)
    gun = -1; onceki = None; basliklar = None
    satirlar = pdf_satirlari(kaynak) if isinstance(kaynak, str) else kaynak
    if True:
        if True:
            for r in satirlar:
                r = [c if c is not None else "" for c in r]
                if any(temiz(c).upper() == "SAAT" for c in r):
                    basliklar = [temiz(c) for c in r]; continue
                if basliklar is None: continue
                saat = next((temiz(c)[:5] for c in r[:3] if SAAT.match(temiz(c)[:5]) or re.match(r"^\d{1,2}:\d{2}:\d{2}$", temiz(c))), None)
                if not saat: continue
                t0 = dk(saat)
                ad = temiz(r[0]).replace("İ", "I").upper()
                acik = {"PAZARTESI": 0, "SALI": 1, "ÇARŞAMBA": 2, "PERŞEMBE": 3, "CUMA": 4, "CUMARTESI": 5, "PAZAR": 6}.get(ad)
                if acik is not None: gun = acik
                elif onceki is None or t0 <= onceki: gun += 1
                onceki = t0
                # sınıf sütunları: başlığı YER/GÜN/SAAT olmayan sütunlar; ardından gelen YER sütunları yer bilgisi
                for j, b in enumerate(basliklar):
                    if not b or b.upper() in ("GÜN", "SAAT", "YER", "GÜNLER"): continue
                    hucre = r[j] if j < len(r) else ""
                    if not temiz(hucre): continue
                    yerler = []
                    k = j + 1
                    while k < len(basliklar) and basliklar[k].upper() == "YER":
                        if k < len(r) and temiz(r[k]): yerler.append(temiz(r[k]))
                        k += 1
                    d, h = ders_hoca(hucre)
                    kayit.append((gun, sinif_adi(b), t0, d, h, " / ".join(yerler)))
    # ardışık saatleri birleştir
    kayit.sort(key=lambda x: (x[0], x[1], x[2]))
    bloklar = []
    for g, s, t0, d, h, y in kayit:
        if bloklar and bloklar[-1][:2] == [g, s] and bloklar[-1][4:7] == [d, h, y] and t0 - bloklar[-1][3] <= 70:
            bloklar[-1][3] = t0; bloklar[-1][7] += 1
        else:
            bloklar.append([g, s, t0, t0, d, h, y, 1])
    # (gün, sınıf) başına bir cümle
    cikti = {}
    for g, s, a, b, d, h, y, n in bloklar:
        gun_adi = GUNLER[g] if 0 <= g < 7 else f"{g+1}. gün"
        parca = f"{fmt(a)}-{fmt(b+50)} arası {d}"
        if h: parca += f" dersi, öğretim elemanı {h}"
        else: parca += " dersi"
        if y: parca += f", derslik/yer: {y}"
        cikti.setdefault((g, s, gun_adi), []).append(parca)
    metinler = []
    for (g, s, gun_adi), parcalar in sorted(cikti.items()):
        metinler.append(f"{bolum} {donem} ders programı, {s}, {gun_adi}: " + "; ".join(parcalar) + ". (Derslik/yer bilgisi dersin yapıldığı salondur, öğretim elemanının ofisi değildir.)")
    return metinler
