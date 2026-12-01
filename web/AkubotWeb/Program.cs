using AkubotWeb.Akubot;

var builder = WebApplication.CreateBuilder(args);

// Kişiye özel ayarlar (Colab tünel adresi, API anahtarı) bu dosyada durur; git'e gönderilmez.
builder.Configuration.AddJsonFile("appsettings.Local.json", optional: true, reloadOnChange: true);

builder.Services.AddControllers();
builder.Services.AddAkubot(builder.Configuration);   // AKÜBot istemcisi

var app = builder.Build();
app.UseDefaultFiles();   // "/" adresinde wwwroot/index.html açılır
app.UseStaticFiles();
app.MapControllers();
app.Run();
