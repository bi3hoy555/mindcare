// tests/MentalHealthAPI.Tests/AuthServiceTests.cs
using FluentAssertions;
using Microsoft.Extensions.Configuration;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Services;

namespace MentalHealthAPI.Tests;

public class AuthServiceTests
{
    private static IConfiguration BuildConfig() =>
        new ConfigurationBuilder().AddInMemoryCollection(new Dictionary<string, string?>
        {
            ["JwtSettings:SecretKey"]   = "super-secret-key-for-testing-only-32chars!!",
            ["JwtSettings:Issuer"]      = "TestIssuer",
            ["JwtSettings:Audience"]    = "TestAudience",
            ["JwtSettings:ExpiryHours"] = "1",
        }).Build();

    // ── Register ──────────────────────────────────────────────
    [Fact]
    public async Task Register_ValidData_ReturnsTokens()
    {
        var db  = TestDbFactory.Create();
        var svc = new AuthService(db, BuildConfig());

        var result = await svc.RegisterAsync(new RegisterRequest(
            FullName: "أحمد محمد",
            Email:    "ahmed@test.com",
            Password: "Pass@1234",
            DateOfBirth: null,
            Gender: "male"
        ));

        result.AccessToken.Should().NotBeNullOrEmpty();
        result.RefreshToken.Should().NotBeNullOrEmpty();
        result.Email.Should().Be("ahmed@test.com");
    }

    [Fact]
    public async Task Register_DuplicateEmail_ThrowsInvalidOperation()
    {
        var db  = TestDbFactory.Create();
        var svc = new AuthService(db, BuildConfig());
        var req = new RegisterRequest("أحمد", "dup@test.com", "Pass@1234", null, null);

        await svc.RegisterAsync(req);

        await svc.Invoking(s => s.RegisterAsync(req))
            .Should().ThrowAsync<InvalidOperationException>()
            .WithMessage("*مستخدم*");
    }

    // ── Login ─────────────────────────────────────────────────
    [Fact]
    public async Task Login_ValidCredentials_ReturnsTokens()
    {
        var db  = TestDbFactory.Create();
        var svc = new AuthService(db, BuildConfig());
        await svc.RegisterAsync(new RegisterRequest("أحمد", "login@test.com", "Pass@1234", null, null));

        var result = await svc.LoginAsync(new LoginRequest("login@test.com", "Pass@1234"));

        result.AccessToken.Should().NotBeNullOrEmpty();
        result.FullName.Should().Be("أحمد");
    }

    [Fact]
    public async Task Login_WrongPassword_ThrowsUnauthorized()
    {
        var db  = TestDbFactory.Create();
        var svc = new AuthService(db, BuildConfig());
        await svc.RegisterAsync(new RegisterRequest("أحمد", "pw@test.com", "CorrectPass", null, null));

        await svc.Invoking(s => s.LoginAsync(new LoginRequest("pw@test.com", "WrongPass")))
            .Should().ThrowAsync<UnauthorizedAccessException>();
    }

    // ── Refresh ───────────────────────────────────────────────
    [Fact]
    public async Task Refresh_ValidToken_ReturnsNewTokens()
    {
        var db  = TestDbFactory.Create();
        var svc = new AuthService(db, BuildConfig());
        var auth = await svc.RegisterAsync(new RegisterRequest("أحمد", "ref@test.com", "Pass@1234", null, null));

        var refreshed = await svc.RefreshTokenAsync(auth.RefreshToken);

        refreshed.AccessToken.Should().NotBe(auth.AccessToken);
    }

    [Fact]
    public async Task Refresh_InvalidToken_ThrowsUnauthorized()
    {
        var db  = TestDbFactory.Create();
        var svc = new AuthService(db, BuildConfig());

        await svc.Invoking(s => s.RefreshTokenAsync("bad-token"))
            .Should().ThrowAsync<UnauthorizedAccessException>();
    }
}
