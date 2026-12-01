using Microsoft.Extensions.Options;

namespace AkubotWeb.Akubot;

public static class AkubotServisleri
{
    /// <summary>Program.cs içinde: builder.Services.AddAkubot(builder.Configuration);</summary>
    public static IServiceCollection AddAkubot(this IServiceCollection services, IConfiguration config)
    {
        services.Configure<AkubotAyarlari>(config.GetSection(AkubotAyarlari.Bolum));
        services.AddHttpClient<AkubotClient>((sp, http) =>
        {
            var a = sp.GetRequiredService<IOptions<AkubotAyarlari>>().Value;
            if (string.IsNullOrWhiteSpace(a.BaseUrl))
                throw new InvalidOperationException("appsettings.json → Akubot:BaseUrl boş. Colab'deki GENEL ADRES'i yazın.");
            http.BaseAddress = new Uri(a.BaseUrl.TrimEnd('/') + "/");
            http.Timeout = TimeSpan.FromSeconds(a.ZamanAsimiSaniye);
            http.DefaultRequestHeaders.Add("X-API-Key", a.ApiKey);
        });
        return services;
    }
}
