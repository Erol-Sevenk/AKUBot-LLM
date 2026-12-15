import pdfplumber, re
def temiz(s): return re.sub(r"\s+", " ", (s or "").replace("\n", " ")).strip()
BASLIK_KELIME = re.compile(r"(yarıyıl|yariyil|dönem|sınıf|seçmeli|zorunlu|güz|bahar)", re.I)

def tablolar_cumle(pdf_yolu, bolum, belge_adi):
    """Her tablo satırını 'başlık: değer' çiftleriyle tek cümleye çevirir; satırın üstündeki yarıyıl/bölüm başlığını da ekler."""
    cumleler = []; baglam = ""; basliklar = None
    for p in pdfplumber.open(pdf_yolu).pages:
        for t in p.extract_tables():
            for r in t:
                hucreler = [temiz(c) for c in r]
                dolu = [c for c in hucreler if c]
                if not dolu: continue
                birlesik = " ".join(dolu)
                # tek hücreli ya da yarıyıl başlığı satırı -> bağlam
                if len(dolu) <= 2 and BASLIK_KELIME.search(birlesik) and not re.search(r"\b[A-ZÇĞİÖŞÜ]{2,5}[- ]?\d{3,4}\b", birlesik):
                    baglam = birlesik; basliklar = None; continue
                # başlık satırı: sayı içermeyen, en az 3 dolu hücre
                if len(dolu) >= 3 and not any(re.fullmatch(r"[\d.,+/ -]+", c) for c in dolu) and re.search(r"(ders|kod|akts|kredi|ad)", birlesik, re.I):
                    basliklar = hucreler; continue
                # alt başlık satırı (T, U, TP, K, A gibi kısa kelimeler) -> başlıkla birleştir
                if basliklar and len(dolu) >= 2 and all(len(c) <= 4 and not any(ch.isdigit() for ch in c) for c in dolu):
                    yeni = list(basliklar) + [""] * (len(hucreler) - len(basliklar))
                    ust = ""
                    for j in range(len(hucreler)):
                        if j < len(basliklar) and basliklar[j]: ust = basliklar[j].rstrip("*")
                        if hucreler[j]:
                            yeni[j] = (ust + " " + hucreler[j]) if ust and ust != hucreler[j] else hucreler[j]
                    basliklar = yeni; continue
                if basliklar and len(dolu) >= 2:
                    ciftler = []
                    for j, c in enumerate(hucreler):
                        if not c: continue
                        b = basliklar[j] if j < len(basliklar) and basliklar[j] else ""
                        ciftler.append(f"{b}: {c}" if b else c)
                    if len(ciftler) >= 2 and not re.match(r"(toplam)", birlesik, re.I):
                        cumleler.append(f"{bolum} – {belge_adi}" + (f" – {baglam}" if baglam else "") + ": " + "; ".join(ciftler) + ".")
                    elif re.match(r"toplam", birlesik, re.I):
                        cumleler.append(f"{bolum} – {belge_adi}" + (f" – {baglam}" if baglam else "") + ": " + " ".join(dolu) + ".")
    return cumleler
