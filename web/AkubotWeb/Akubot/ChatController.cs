using Microsoft.AspNetCore.Mvc;

namespace AkubotWeb.Akubot;

public sealed record ChatIstegi(string Soru, List<GecmisMesaj>? Gecmis = null, string? RagTipi = null);

[ApiController]
[Route("api/chat")]
public sealed class ChatController(AkubotClient akubot) : ControllerBase
{
    /// <summary>POST /api/chat  { "soru": "...", "gecmis": [ { "rol": "kullanici", "metin": "..." }, ... ] }</summary>
    [HttpPost]
    public async Task<IActionResult> Sor([FromBody] ChatIstegi istek, CancellationToken ct)
    {
        // Takip soruları kısa olabilir ("telefonu ne?"), bu yüzden alt sınır 2 karakter
        if (string.IsNullOrWhiteSpace(istek.Soru) || istek.Soru.Trim().Length < 2)
            return BadRequest(new { hata = "Lütfen bir soru yazın." });
        try
        {
            return Ok(await akubot.SorAsync(istek.Soru, istek.Gecmis, ragTipi: istek.RagTipi, ct: ct));
        }
        catch (AkubotServisHatasi ex)
        {
            return StatusCode(StatusCodes.Status503ServiceUnavailable, new { hata = ex.Message });
        }
    }

    /// <summary>GET /api/chat/durum → Python servisi ayakta mı?</summary>
    [HttpGet("durum")]
    public async Task<IActionResult> Durum(CancellationToken ct) =>
        Ok(new { ayakta = await akubot.AyaktaMiAsync(ct) });
}
