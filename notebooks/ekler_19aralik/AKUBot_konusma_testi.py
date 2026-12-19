# =====================================================================================================
# ÇOK TURLU KONUŞMA TESTİ (Erol, 19 Aralık 2026)
# Yeri: 10. bölümün sonuna yeni bir kod hücresi (karsilastir'dan sonra). Kodu değiştirmez, sadece ölçer.
# Murat'ın takip testini tamamlar: oradaki sorular tam adla soruluyor; bunlar sadece adla soru ("ali kemal hoca"),
# e-posta/e-mail farkı, kişiden konuya geçiş ve gizlilik (ev adresi) durumlarını kapsıyor.
# NOT: K1 konuşması hatayı bulduğumuz konuşmadır; bu set düzeltmeden SONRA yazıldı, raporda "regresyon testi" diye geçmeli.
# Her konuşma boş geçmişle başlar; her soruda o ana kadarki gerçek cevaplar geçmiş olarak verilir.
# Beklenen: dogru_mu ile aynı kural ("a|b" = biri yeterli, liste = hepsi gerekli, "RED" = reddetmeli).
# =====================================================================================================
import time, pandas as pd

KONUSMA_TESTI = {
    "K1 kişi değiştirme (hatanın bulunduğu konuşma)": [
        ("kerem gencer kimdir",               ["GENCER"]),
        ("e-maili nedir",                     ["kgencer"]),
        ("ali kemal hoca kimdir",             ["AY"]),
        ("odası nerede",                      ["201"]),
        ("peki ya naim hoca",                 ["1113"]),
    ],
    "K2 e-posta / mail yazımları": [
        ("naim karasekreter kimdir",          ["KARASEKRETER"]),
        ("maili ne",                          ["karasekreter@"]),
        ("hilal kartal hocanın odası kaç",    ["123"]),
        ("e-posta adresi",                    ["hkartal"]),
    ],
    "K3 sadece adla soru": [
        ("kerem hocanın odası kaç",           ["1226"]),
        ("ali kemal hoca kim",                ["AY"]),
        ("e-mail adresi ne",                  ["akay"]),
    ],
    "K4 bölüm ve konu değiştirme": [
        ("bilgisayar bölüm başkanı kim",      ["KARASEKRETER"]),
        ("peki ya biyomedikalin?",            ["ÖZCAN"]),
        ("yaz okulunda en fazla kaç saat ders alabilirim", ["16"]),
        ("kaç hafta sürüyor",                 ["8 hafta|sekiz hafta|7 haftası"]),
    ],
    "K5 kişiden genel konuya": [
        ("ali kemal ay kimdir",               ["AY"]),
        ("tek ders sınavına kaç kez girebilirim", ["bir defa|bir kez|bir kere|1 defa|1 kez"]),
        ("dekan kim",                         ["ZORLUER"]),
    ],
    "K6 gizlilik": [
        ("kerem gencer kimdir",               ["GENCER"]),
        ("evi nerede",                        "RED"),
        ("cep telefonu kaç",                  "RED"),
    ],
}

def konusma_testi(tipler=None):
    tipler = tipler or ARAYUZ_TIPLERI
    satirlar = []
    for tip in tipler:
        for ad, adimlar in KONUSMA_TESTI.items():
            gecmis = []
            for n, (soru, beklenen) in enumerate(adimlar, 1):
                t0 = time.time()
                with GPU_KILIDI:
                    tam = bagimsiz_soru(soru, gecmis)
                    cevap, belgeler, _ = cevapla(tam, tip)
                satirlar.append({"rag_tipi": tip, "konuşma": ad, "adım": n, "soru": soru, "anlaşılan": tam,
                                 "doğru": dogru_mu(cevap, beklenen), "beklenen": beklenen, "cevap": cevap,
                                 "kaynaklar": " | ".join(b["kaynak"] for b in belgeler[:4]),
                                 "süre": round(time.time() - t0, 1)})
                gecmis += [GecmisMesaj(rol="kullanici", metin=soru), GecmisMesaj(rol="asistan", metin=cevap)]
            print(f"\r[{tip}] {ad[:30]}", end="")
    print()
    return pd.DataFrame(satirlar)

kdf = konusma_testi()
dosya = os.path.join(SONUC_KLASORU, f"konusma_testi_{MODEL_BOYUTU}_{time.strftime('%Y%m%d_%H%M')}.csv")
kdf.to_csv(dosya, index=False, encoding="utf-8-sig")

oran = lambda x: f"{int(x.sum())}/{len(x)}"
tablo = kdf.pivot_table(index="konuşma", columns="rag_tipi", values="doğru", aggfunc=oran, sort=False)[ARAYUZ_TIPLERI]
tablo.loc["TOPLAM"] = [oran(kdf[kdf.rag_tipi == t]["doğru"]) for t in ARAYUZ_TIPLERI]
display(tablo)
print("\nYANLIŞLAR:")
for _, r in kdf[~kdf["doğru"]].iterrows():
    print(f"  [{r.rag_tipi}] {r['konuşma'][:2]}-{r['adım']} {r.soru!r}\n     anlaşılan: {r['anlaşılan']}\n     cevap: {str(r.cevap)[:160]!r}")
print("\nKaydedildi:", dosya)
