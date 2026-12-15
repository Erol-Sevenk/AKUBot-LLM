using System.Text.Json.Serialization;

namespace AkubotWeb.Akubot;

/// <summary>Sohbet geçmişindeki bir mesaj. Rol: "kullanici" ya da "asistan".</summary>
public sealed record GecmisMesaj(
    [property: JsonPropertyName("rol")] string Rol,
    [property: JsonPropertyName("metin")] string Metin);

/// <summary>Python servisine gönderilen istek.</summary>
public sealed record SoruIstegi(
    [property: JsonPropertyName("soru")] string Soru,
    [property: JsonPropertyName("gecmis")] IReadOnlyList<GecmisMesaj> Gecmis,
    [property: JsonPropertyName("lora")] bool? Lora = null,
    [property: JsonPropertyName("rag_tipi")] string? RagTipi = null);

/// <summary>Cevabın dayandığı belge parçası.</summary>
public sealed record KaynakBilgisi(
    [property: JsonPropertyName("bolum")] string Bolum,
    [property: JsonPropertyName("dosya")] string Dosya,
    [property: JsonPropertyName("etiket")] string Etiket,
    [property: JsonPropertyName("skor")] double Skor);

/// <summary>Python servisinin döndürdüğü cevap.</summary>
public sealed record AkubotCevap(
    [property: JsonPropertyName("cevap")] string Cevap,
    [property: JsonPropertyName("reddedildi")] bool Reddedildi,
    [property: JsonPropertyName("kaynaklar")] IReadOnlyList<KaynakBilgisi> Kaynaklar,
    [property: JsonPropertyName("sure_ms")] int SureMs,
    [property: JsonPropertyName("anlasilan_soru")] string? AnlasilanSoru = null,
    [property: JsonPropertyName("rag_tipi")] string? RagTipi = null,
    [property: JsonPropertyName("silinen_bilgi")] IReadOnlyList<string>? SilinenBilgi = null);

/// <summary>appsettings.json → "Akubot" bölümü.</summary>
public sealed class AkubotAyarlari
{
    public const string Bolum = "Akubot";
    public string BaseUrl { get; set; } = "";
    public string ApiKey { get; set; } = "";
    public int ZamanAsimiSaniye { get; set; } = 120;
}
