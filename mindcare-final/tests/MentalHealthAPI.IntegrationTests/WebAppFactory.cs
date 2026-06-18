// tests/MentalHealthAPI.IntegrationTests/WebAppFactory.cs
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using MentalHealthAPI.Data;

namespace MentalHealthAPI.IntegrationTests;

/// <summary>
/// Bootstraps a real in-memory ASP.NET test server with:
/// - InMemory database (no SQL Server needed)
/// - JWT secret injected via configuration
/// - AI service replaced with a no-op HttpClient
/// </summary>
public class WebAppFactory : WebApplicationFactory<Program>
{
    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Test");

        builder.ConfigureAppConfiguration((_, cfg) =>
        {
            cfg.AddInMemoryCollection(new Dictionary<string, string?>
            {
                ["JwtSettings:SecretKey"]   = "integration-test-secret-key-minimum-32-chars!!",
                ["JwtSettings:Issuer"]      = "TestIssuer",
                ["JwtSettings:Audience"]    = "TestAudience",
                ["JwtSettings:ExpiryHours"] = "1",
                ["AiService:BaseUrl"]       = "http://localhost:9999",   // unused in tests
            });
        });

        builder.ConfigureServices(services =>
        {
            // Replace real SQL Server DbContext with in-memory
            var descriptor = services.SingleOrDefault(
                d => d.ServiceType == typeof(DbContextOptions<AppDbContext>));
            if (descriptor != null) services.Remove(descriptor);

            services.AddDbContext<AppDbContext>(opt =>
                opt.UseInMemoryDatabase($"TestDb_{Guid.NewGuid()}"));

            // Replace AI HttpClient with a mock that always returns 200
            services.AddHttpClient<IAiService, AiService>(c =>
                c.BaseAddress = new Uri("http://localhost:9999"));
        });
    }
}
