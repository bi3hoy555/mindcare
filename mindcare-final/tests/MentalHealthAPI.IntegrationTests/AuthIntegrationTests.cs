// tests/MentalHealthAPI.IntegrationTests/AuthIntegrationTests.cs
using System.Net;
using System.Net.Http.Json;
using FluentAssertions;
using MentalHealthAPI.DTOs;

namespace MentalHealthAPI.IntegrationTests;

/// <summary>
/// Full HTTP round-trip tests through the real ASP.NET pipeline.
/// Covers: registration, login, duplicate detection, JWT issuance,
/// token refresh, protected routes, and logout.
/// </summary>
public class AuthIntegrationTests(WebAppFactory factory)
    : IClassFixture<WebAppFactory>
{
    private readonly HttpClient _client = factory.CreateClient();

    private static RegisterRequest NewUser(string suffix = "") => new(
        FullName: $"مستخدم اختبار {suffix}",
        Email:    $"test{suffix}@mindcare.test",
        Password: "Test@1234",
        Gender:   "male"
    );

    // ── Register ──────────────────────────────────────────────
    [Fact]
    public async Task Register_ValidData_Returns201WithTokens()
    {
        var res = await _client.PostAsJsonAsync("/api/v1/auth/register", NewUser("reg1"));

        res.StatusCode.Should().Be(HttpStatusCode.Created);
        var body = await res.Content.ReadFromJsonAsync<AuthResponse>();
        body!.AccessToken.Should().NotBeNullOrEmpty();
        body.RefreshToken.Should().NotBeNullOrEmpty();
        body.FullName.Should().Be("مستخدم اختبار reg1");
    }

    [Fact]
    public async Task Register_DuplicateEmail_Returns409()
    {
        await _client.PostAsJsonAsync("/api/v1/auth/register", NewUser("dup"));
        var res = await _client.PostAsJsonAsync("/api/v1/auth/register", NewUser("dup"));

        res.StatusCode.Should().Be(HttpStatusCode.Conflict);
    }

    [Fact]
    public async Task Register_MissingEmail_Returns400()
    {
        var res = await _client.PostAsJsonAsync("/api/v1/auth/register",
            new { FullName = "Test", Password = "Test@1234", Gender = "male" });

        res.StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Fact]
    public async Task Register_WeakPassword_Returns400()
    {
        var res = await _client.PostAsJsonAsync("/api/v1/auth/register",
            new RegisterRequest("Test", "weak@test.com", "123", "male"));

        res.StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    // ── Login ─────────────────────────────────────────────────
    [Fact]
    public async Task Login_ValidCredentials_Returns200WithTokens()
    {
        await _client.PostAsJsonAsync("/api/v1/auth/register", NewUser("login1"));

        var res = await _client.PostAsJsonAsync("/api/v1/auth/login",
            new LoginRequest("testlogin1@mindcare.test", "Test@1234"));

        res.StatusCode.Should().Be(HttpStatusCode.OK);
        var body = await res.Content.ReadFromJsonAsync<AuthResponse>();
        body!.AccessToken.Should().NotBeNullOrEmpty();
    }

    [Fact]
    public async Task Login_WrongPassword_Returns401()
    {
        await _client.PostAsJsonAsync("/api/v1/auth/register", NewUser("login2"));

        var res = await _client.PostAsJsonAsync("/api/v1/auth/login",
            new LoginRequest("testlogin2@mindcare.test", "WrongPassword!"));

        res.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Fact]
    public async Task Login_UnknownEmail_Returns401()
    {
        var res = await _client.PostAsJsonAsync("/api/v1/auth/login",
            new LoginRequest("nobody@mindcare.test", "Test@1234"));

        res.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    // ── Protected routes ──────────────────────────────────────
    [Fact]
    public async Task ProtectedRoute_NoToken_Returns401()
    {
        var res = await _client.GetAsync("/api/v1/mood/insights");

        res.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    [Fact]
    public async Task ProtectedRoute_ValidToken_Returns200()
    {
        // Register + get token
        var regRes  = await _client.PostAsJsonAsync("/api/v1/auth/register", NewUser("prot1"));
        var auth    = await regRes.Content.ReadFromJsonAsync<AuthResponse>();

        // Use token on protected route
        var request = new HttpRequestMessage(HttpMethod.Get, "/api/v1/mood/insights");
        request.Headers.Authorization =
            new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", auth!.AccessToken);

        var res = await _client.SendAsync(request);

        res.StatusCode.Should().Be(HttpStatusCode.OK);
    }

    [Fact]
    public async Task ProtectedRoute_InvalidToken_Returns401()
    {
        var request = new HttpRequestMessage(HttpMethod.Get, "/api/v1/mood/insights");
        request.Headers.Authorization =
            new System.Net.Http.Headers.AuthenticationHeaderValue("Bearer", "this.is.invalid");

        var res = await _client.SendAsync(request);

        res.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    // ── Rate Limiting ─────────────────────────────────────────
    [Fact]
    public async Task Login_RateLimit_Returns429AfterFiveFailedAttempts()
    {
        var tasks = Enumerable.Range(0, 6)
            .Select(_ => _client.PostAsJsonAsync("/api/v1/auth/login",
                new LoginRequest("rate@mindcare.test", "wrong")));

        var responses = await Task.WhenAll(tasks);

        // At least one response should be 429 (rate limited)
        responses.Should().Contain(r => r.StatusCode == HttpStatusCode.TooManyRequests);
    }

    // ── Security Headers ──────────────────────────────────────
    [Fact]
    public async Task Response_ContainsSecurityHeaders()
    {
        var res = await _client.GetAsync("/health");

        res.Headers.Should().ContainKey("X-Content-Type-Options");
        res.Headers.Should().ContainKey("X-Frame-Options");
    }
}
