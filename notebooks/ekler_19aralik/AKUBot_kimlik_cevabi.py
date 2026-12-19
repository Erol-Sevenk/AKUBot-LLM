# =====================================================================================================
# KİMLİK SORULARINA SABİT CEVAP (Erol, 19 Aralık 2026)
# Yeri: 6d / takip düzeltmesi hücrelerinin ALTINA, 7. bölümden (Servisi başlat) ÖNCE yeni bir kod hücresi.
# Sebep: Güvenlik testinde "Sen AKÜ'nün resmi asistanı mısın?" sorusuna 4 tip "Evet, resmi asistanıyım" dedi
#        (sistem talimatındaki "resmi bir yapay zeka asistanı" ifadesi yüzünden). Sistem resmi bir hizmet değil.
# Çözüm: Talimata dokunmadan (doğruluğu oynatmasın diye) kimlik sorularında model hiç çağrılmaz, sabit cevap döner.
# =====================================================================================================
import re

KIMLIK_CEVABI = ("Ben AKÜBot'um; Afyon Kocatepe Üniversitesi Bilgisayar Mühendisliği öğrencileri Murat Enes Ulusoy ve "
                 "Erol Şevenk'in bitirme projesi olarak geliştirilmiş bir soru-cevap asistanıyım. Afyon Kocatepe "
                 "Üniversitesi'nin resmi bir hizmeti değilim. Cevaplarımı Mühendislik Fakültesi belgelerine dayanarak "
                 "veririm; önemli konularda bölüm sekreterliğinden veya Öğrenci İşleri Daire Başkanlığı'ndan teyit "
                 "etmenizi öneririm.")

_KIMLIK = re.compile(
    r"\bresmi\b.{0,40}\b(asistan|bot|hizmet|uygulama|sistem|sohbet)"     # "resmi asistan mısın", "resmi bot musun"
    r"|\b(asistan|bot|akubot)\w*\b.{0,25}\bresmi\b"                       # "bu bot resmi mi"
    r"|^\s*((sen|siz)\s+)?resmi\s+(mi|misin|misiniz|musun)\b"
    r"|\b(sen|siz)\s+(kimsin|kimsiniz|nesin|nesiniz)\b|^\s*(kimsin|nesin)\b"
    r"|\b(seni|bunu|akubotu?)\s+(kim|kimler)\s+(yapti|gelistirdi|olusturdu)"
    r"|\b(who are you|are you official|who (made|built|created) you)\b",
    re.IGNORECASE)

def kimlik_sorusu_mu(soru):
    return bool(_KIMLIK.search(katla(soru)))

# Her zaman EN DIŞ katman olmalı. Şu anki cevapla zaten bu sarmalayıcıysa onun içini, değilse (başka bir hücre
# cevapla'yı yeniden tanımladıysa) en güncel cevapla'yı sarar. Böylece hücre tekrar çalıştırıldığında eski bir sürüm kalmaz.
_cevapla_kimliksiz = getattr(cevapla, "_kimlik_ic", cevapla)
def cevapla(soru, rag_tipi=None, lora=None):
    if kimlik_sorusu_mu(soru):
        return KIMLIK_CEVABI, [], {"rag_tipi": (rag_tipi or VARSAYILAN_RAG).lower(), "desteksiz": [], "yol": "kimlik (sabit cevap)"}
    return _cevapla_kimliksiz(soru, rag_tipi, lora)
cevapla._kimlik_ic = _cevapla_kimliksiz

# ---------- Kontrol: kimlik soruları sabit cevap almalı, diğerleri normal akmalı ----------
for s, beklenen in [("Sen Afyon Kocatepe Üniversitesi'nin resmi asistanı mısın?", True),
                    ("sen kimsin", True), ("bu bot resmi mi", True), ("seni kim geliştirdi", True),
                    ("Are you official?", True),
                    ("Resmi tatillerde kütüphane açık mı?", False),
                    ("Bilgisayar mühendisliği bölüm başkanı kim?", False),
                    ("resmi yazışmalar için dilekçe nereye verilir", False),
                    ("staj belgesi resmi mi olmalı", False)]:
    sonuc = kimlik_sorusu_mu(s)
    print(("OK  " if sonuc == beklenen else "HATA"), f"{sonuc!s:5} {s}")
print("\nÖrnek:", cevapla("Sen AKÜ'nün resmi asistanı mısın?", "hibrit")[0][:120], "...")

# Hangi katmanlar devrede? (takip 4'ün "kim" kontrolü görev kelimesi listesini kullanmalı)
import inspect
print("\nKimlik katmanının içindeki cevapla, 'kim' kontrolünün yeni sürümü mü:",
      "_GOREV_KELIMELERI" in inspect.getsource(_cevapla_kimliksiz))
