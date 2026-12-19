# ===================== Kurumsal ek bilgiler (belgelerde olmayan, ekibin eklediği) =====================
# Fakülte belgelerinde geçmeyen ama öğrencilerin sorduğu üniversite geneli bilgiler.
# Her kayıt bir "soru-cevap kartı" olarak indekse eklenir (kaynak: kurumsal_ek.json).
# Yeni bilgi eklemek için EK_BILGILER listesine satır ekleyip hücreyi tekrar çalıştırın;
# hücre önceki ek kayıtları silip yeniden ekler. Bilgi değişirse (ör. yeni rektör) buradan güncelleyin.
EK_GUNCELLEME = "Aralık 2026"
EK_BILGILER = [
    ("Afyon Kocatepe Üniversitesi rektörü kimdir? AKÜ rektörü kim?",
     "Afyon Kocatepe Üniversitesi Rektörü Prof. Dr. Mehmet KARAKAŞ'tır."),
]

def _ek_parca(soru, cevap):
    return {**{k: None for k in PARCALAR[0]}, "kaynak": "kurumsal_ek.json", "bolum": "Genel",
            "metin": f"Soru: {soru}\nCevap: {cevap} (Bilgi güncelleme: {EK_GUNCELLEME})"}

_tut = [i for i, p in enumerate(PARCALAR) if p["kaynak"] != "kurumsal_ek.json"]
_vek = indeks.reconstruct_n(0, indeks.ntotal)[_tut]
_eski = len(PARCALAR) - len(_tut)
PARCALAR = [PARCALAR[i] for i in _tut]
_yeniler = [_ek_parca(s, c) for s, c in EK_BILGILER]
_ind = faiss.IndexFlatIP(_vek.shape[1])
_ind.add(np.ascontiguousarray(_vek))
_ind.add(np.ascontiguousarray(gomme([p["metin"] for p in _yeniler]), dtype="float32"))
PARCALAR = PARCALAR + _yeniler
for _i, _p in enumerate(PARCALAR):
    _p["_i"] = _i
indeks = _ind
bm25 = BM25Okapi([tokenlar(f"{p['bolum']} {p['metin']}") for p in PARCALAR])
assert indeks.ntotal == len(PARCALAR)
print(f"İndeks: {len(PARCALAR)} parça (eski {_eski} ek kayıt çıkarıldı, {len(_yeniler)} eklendi)")
# Rektörün soyadını takip katmanına tanıt
SOYAD_KUMESI.add("karakas"); AD_KUMESI.add("mehmet")

print("\nKontrol (hibrit):")
for _s, _b in [("rektör kim?", "KARAKAŞ"), ("aku rektörü kimdir", "KARAKAŞ"), ("dekan kim", "ZORLUER")]:
    with GPU_KILIDI:
        _c, _bl, _ = cevapla(bagimsiz_soru(_s, []), "hibrit")
    print(f"  {'OK ' if _b in _c else 'YOK'} {_s!r:24} -> {_c[:100]!r} | {[b['kaynak'] for b in _bl[:2]]}")
