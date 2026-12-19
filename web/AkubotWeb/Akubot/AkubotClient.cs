using System.Net;
using System.Net.Http.Json;

namespace AkubotWeb.Akubot;

/// <summary>Servis kapalıysa ya da hata verdiyse fırlatılır; mesajı kullanıcıya gösterilebilir.</summary>
public sealed class AkubotServisHatasi(string mesaj, Exception? ic = null) : Exception(mesaj, ic);

/// <summary>Colab'de çalışan AKÜBot FastAPI servisini çağıran istemci (typed HttpClient).</summary>
public sealed class AkubotClient(HttpClient http, ILogger<AkubotClient> log)
{
    /// <summary>En fazla bu kadar önceki mesaj servise gönderilir (v5.8 M6: son 20 tur = 40 mesaj).</summary>
    private const int GecmisSiniri = 40;

    public async Task<AkubotCevap> SorAsync(string soru, IEnumerable<GecmisMesaj>? gecmis = null,
                                            bool? lora = null, string? ragTipi = null, CancellationToken ct = default)
    {
        if (string.IsNullOrWhiteSpace(soru) || soru.Trim().Length < 2)
            throw new ArgumentException("Soru en az 2 karakter olmalı.", nameof(soru));

        var temizGecmis = (gecmis ?? [])
            .Where(m => (m.Rol == "kullanici" || m.Rol == "asistan") && !string.IsNullOrWhiteSpace(m.Metin))
            .Select(m => m with { Metin = m.Metin.Length > 2000 ? m.Metin[..2000] : m.Metin })
            .TakeLast(GecmisSiniri)
            .ToList();

        HttpResponseMessage yanit;
        try
        {
            yanit = await http.PostAsJsonAsync("sor", new SoruIstegi(soru.Trim(), temizGecmis, lora, ragTipi), ct);
        }
        catch (TaskCanceledException ex) when (!ct.IsCancellationRequested)
        {
            log.LogWarning(ex, "AKÜBot servisi zaman aşımına uğradı");
            throw new AkubotServisHatasi("AKÜBot şu an yoğun, lütfen biraz sonra tekrar deneyin.", ex);
        }
        catch (HttpRequestException ex)
        {
            log.LogError(ex, "AKÜBot servisine ulaşılamadı ({BaseAddress})", http.BaseAddress);
            throw new AkubotServisHatasi("AKÜBot servisine ulaşılamıyor. Colab servisinin açık olduğundan ve adresin güncel olduğundan emin olun.", ex);
        }

        using (yanit)
        {
            if (yanit.StatusCode == HttpStatusCode.Unauthorized)
                throw new AkubotServisHatasi("API anahtarı geçersiz. appsettings.json → Akubot:ApiKey değerini kontrol edin.");
            if (!yanit.IsSuccessStatusCode)
            {
                var govde = await yanit.Content.ReadAsStringAsync(ct);
                log.LogError("AKÜBot servisi {Kod} döndü: {Govde}", (int)yanit.StatusCode, govde);
                throw new AkubotServisHatasi($"AKÜBot servisi hata döndü ({(int)yanit.StatusCode}).");
            }
            return await yanit.Content.ReadFromJsonAsync<AkubotCevap>(cancellationToken: ct)
                   ?? throw new AkubotServisHatasi("AKÜBot servisinden boş cevap geldi.");
        }
    }

    public async Task<bool> AyaktaMiAsync(CancellationToken ct = default)
    {
        try { return (await http.GetAsync("saglik", ct)).IsSuccessStatusCode; }
        catch { return false; }
    }
}
