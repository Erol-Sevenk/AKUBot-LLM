import sys, os, re, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ders_prog import haftalik, xlsx_satirlari
from genel_tablo import tablolar_cumle
from mufredat import mufredat
from ins_yl import ins_yl
from resim_metinleri import RESIM
from elle_metinler import ELLE
# Belge klasörü (Drive'daki "Mühendislik fak" klasörünün yerel kopyası): python hepsi.py <klasör>
K = (sys.argv[1] if len(sys.argv) > 1 else "Mühendislik fak").rstrip("/") + "/"
def sinif(h):
    m = re.search(r"(\d)\s*$", h) or re.search(r"^(\d)\.", h)
    return f"{m.group(1)}. sınıf" if m else h.title()
kayitlar = []   # {bolum, kaynak, metin}
def ekle(bolum, dosya, metinler):
    for m in metinler: kayitlar.append({"bolum": bolum, "kaynak": os.path.basename(dosya), "metin": m})

# 1) haftalık ders programları
for f, b, d in [("bilgisayar müh/2026-2027_GUZ-BilMuh_Ders_Programi_v5.pdf", "Bilgisayar Mühendisliği", "2026-2027 güz yarıyılı"),
                ("elektrik müh/EK0_2026-2027_GUZ_DersProgrami_TumBolumler_v9_MOR.pdf", "Elektrik Mühendisliği", "2026-2027 güz yarıyılı"),
                ("harita müh/26-27-Guz-HM-Ders_Programi_v3.pdf", "Harita Mühendisliği", "2026-2027 güz yarıyılı"),
                ("inşaat müh/2026-2027_GUZ-Ders-Programlari_Ins_Muh_v260929-.pdf", "İnşaat Mühendisliği", "2026-2027 güz yarıyılı")]:
    ekle(b, f, haftalik(K + f, b, sinif, d))
for f, b, d in [("jeoloji müh/2026-2027_GUZ-Ders-Programlari_Jeoloji-Muhendisligi_v2.xlsx", "Jeoloji Mühendisliği", "2026-2027 güz yarıyılı"),
                ("biyomedikal müh/2025-2026BaharBiyomedikalDersProgrami.xlsx", "Biyomedikal Mühendisliği", "2025-2026 bahar yarıyılı")]:
    ekle(b, f, haftalik(xlsx_satirlari(K + f), b, sinif, d))
ekle("İnşaat Mühendisliği", "26-27-GUZ-YL-DERS-PROGRAMI-v260918_v2.pdf", ins_yl(K + "inşaat müh/26-27-GUZ-YL-DERS-PROGRAMI-v260918_v2.pdf"))

# 2) ortak / seçmeli dersler
for f in ["elektrik müh/2026-2027-GUZ-Secmeli-Dersler-Grup-ve-Derslikleri_v260826.pdf", "elektrik müh/EK2_2026-2027-GUZ_OrtakDersler_Revize2.pdf"]:
    ekle("Mühendislik Fakültesi (Genel)", f, tablolar_cumle(K + f, "Mühendislik Fakültesi", "2026-2027 güz yarıyılı fakülte ortak ve seçmeli dersler"))

# 3) müfredat / ders planları: aynı yarıyıl satırlarını tek parçada topla
def grupla(bolum, dosya, cumleler):
    gruplar = {}
    for c in cumleler:
        on, _, govde = c.partition(": ")
        gruplar.setdefault(on, []).append(govde.rstrip("."))
    for on, govdeler in gruplar.items():
        parca, uzunluk = [], 0
        for g in govdeler:
            parca.append(g); uzunluk += len(g)
            if uzunluk > 900:
                kayitlar.append({"bolum": bolum, "kaynak": os.path.basename(dosya), "metin": on + " dersleri: " + " | ".join(parca) + "."}); parca, uzunluk = [], 0
        if parca:
            kayitlar.append({"bolum": bolum, "kaynak": os.path.basename(dosya), "metin": on + " dersleri: " + " | ".join(parca) + "."})
for f, b, a in [("Gıda müh/Gida_Muh_Lisans.pdf", "Gıda Mühendisliği", "lisans ders planı"),
                ("Gıda müh/Ders_Programi_DR-2.pdf", "Gıda Mühendisliği", "doktora ders planı"),
                ("Gıda müh/Ders_Programi_YL.pdf", "Gıda Mühendisliği", "yüksek lisans ders planı"),
                ("elektrik müh/yeni_mufredat_2022_v2.pdf", "Elektrik Mühendisliği", "2022 müfredatı"),
                ("Gıda müh/2026-Mufredati.pdf", "Gıda Mühendisliği", "2026 müfredatı")]:
    grupla(b, f, mufredat(K + f, b, a))
for f, b, a in [("harita müh/HRT-YL.pdf", "Harita Mühendisliği", "yüksek lisans ders planı (T: teorik, U: uygulama, TP: toplam, K: ulusal kredi, A: AKTS)"),
                ("harita müh/HRT-DR.pdf", "Harita Mühendisliği", "doktora ders planı (T: teorik, U: uygulama, TP: toplam, K: ulusal kredi, A: AKTS)"),
                ("bilgisayar müh/mufredat_25062026.pdf", "Bilgisayar Mühendisliği", "2026 müfredatı"),
                ("jeoloji müh/2026_Mufredat_Tum.pdf", "Jeoloji Mühendisliği", "2026 müfredatı"),
                ("kimya müh/KIMYA-MUHENDISLIGI-MUFREDAT-2021.pdf", "Kimya Mühendisliği", "2021 müfredatı"),
                ("malzeme müh/2025-Mufedati-MBVM-22.06.2026.pdf", "Malzeme Bilimi ve Mühendisliği", "2025 müfredatı")]:
    grupla(b, f, tablolar_cumle(K + f, b, a))

# 4) resimler ve elle yazılanlar
for b, f, m in RESIM + ELLE: ekle(b, f, [m])

json.dump(kayitlar, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tablo_metinleri.json"), "w"), ensure_ascii=False, indent=1)
from collections import Counter
c = Counter(k["kaynak"] for k in kayitlar)
print(len(kayitlar), "parça,", len(c), "kaynak")
for k, v in sorted(c.items()): print(f"  {v:3d}  {k}")
print("uzunluk ort/maks:", sum(len(k["metin"]) for k in kayitlar)//len(kayitlar), max(len(k["metin"]) for k in kayitlar))
