import os
import pdfplumber, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ders_prog import ders_hoca, dk, fmt
def ins_yl(pdf):
    t = pdfplumber.open(pdf).pages[0].extract_tables()[0]
    gunler = {}; saat = None; kayit = {}
    for r in t:
        r = [(c or "").strip() for c in r]
        if "Saat" in r:
            gunler = {j: c for j, c in enumerate(r) if c in ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma")}; continue
        if not gunler: continue
        z = next((c for c in r[:2] if re.match(r"^\d{2}:\d{2}$", c)), None)
        if z: saat = dk(z)
        if saat is None: continue
        for j, c in enumerate(r):
            if j < 2 or not c: continue
            g = gunler[min(gunler, key=lambda k: abs(k - j))]
            d, h = ders_hoca(c)
            kayit.setdefault((g, d, h), []).append(saat)
    sira = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"]
    gun_ders = {}
    for (g, d, h), ss in kayit.items():
        ss = sorted(set(ss))
        gun_ders.setdefault(g, []).append((ss[0], f"{fmt(ss[0])}-{fmt(ss[-1] + 50)} arası {d} dersi" + (f", öğretim üyesi {h}" if h else "")))
    return [f"İnşaat Mühendisliği yüksek lisans 2026-2027 güz yarıyılı ders programı, {g}: " + "; ".join(x for _, x in sorted(gun_ders[g])) + "."
            for g in sira if g in gun_ders]
