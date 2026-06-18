// tests/MentalHealthAPI.IntegrationTests/MoodIntegrationTests.cs
using System.Net;
using System.Net.Http.Headers;
using System.Net.Http.Json;
using FluentAssertions;
using MentalHealthAPI.DTOs;

namespace MentalHealthAPI.IntegrationTests;

public class MoodIntegrationTests(WebAppFactory factory)
    : IClassFixture<WebAppFactory>
{
    private readonly HttpClient _client = factory.CreateClient();

    private async Task<string> GetTokenAsync(string suffix = "mood")
    {
        var reg = await _client.PostAsJsonAsync("/api/v1/auth/register",
            new RegisterRequest($"User {suffix}", $"{suffix}@test.com", "Test@1234", "female"));
        var auth = await reg.Content.ReadFromJsonAsync<AuthResponse>();
        return auth!.AccessToken;
    }

    private HttpRequestMessage Authenticated(HttpMethod method, string url, string token,
        object? body = null)
    {
        var req = new HttpRequestMessage(method, url);
        req.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
        if (body != null)
            req.Content = JsonContent.Create(body);
        return req;
    }

    // ── Log mood ──────────────────────────────────────────────
    [Fact]
    public async Task LogMood_ValidPayload_Returns201()
    {
        var token = await GetTokenAsync("mood1");
        var req   = Authenticated(HttpMethod.Post, "/api/v1/mood",  token,
            new { MoodType = "happy", MoodScore = 8, Notes = "يوم جيد", Tags = (string?)null });

        var res = await _client.SendAsync(req);

        res.StatusCode.Should().Be(HttpStatusCode.Created);
        var body = await res.Content.ReadFromJsonAsync<MoodLogResponse>();
        body!.MoodType.Should().Be("happy");
        body.MoodScore.Should().Be(8);
    }

    [Fact]
    public async Task LogMood_InvalidScore_Returns400()
    {
        var token = await GetTokenAsync("mood2");
        var req   = Authenticated(HttpMethod.Post, "/api/v1/mood", token,
            new { MoodType = "happy", MoodScore = 15 });   // score > 10

        var res = await _client.SendAsync(req);

        res.StatusCode.Should().Be(HttpStatusCode.BadRequest);
    }

    [Fact]
    public async Task LogMood_Unauthenticated_Returns401()
    {
        var res = await _client.PostAsJsonAsync("/api/v1/mood",
            new { MoodType = "happy", MoodScore = 7 });

        res.StatusCode.Should().Be(HttpStatusCode.Unauthorized);
    }

    // ── Insights ──────────────────────────────────────────────
    [Fact]
    public async Task GetInsights_EmptyHistory_ReturnsZeroStats()
    {
        var token = await GetTokenAsync("mood3");
        var req   = Authenticated(HttpMethod.Get, "/api/v1/mood/insights?days=30", token);

        var res  = await _client.SendAsync(req);
        res.StatusCode.Should().Be(HttpStatusCode.OK);

        var body = await res.Content.ReadFromJsonAsync<MoodInsightsResponse>();
        body!.TotalLogs.Should().Be(0);
        body.AverageScore.Should().Be(0);
    }

    [Fact]
    public async Task GetInsights_AfterLogging_CorrectAverage()
    {
        var token = await GetTokenAsync("mood4");

        // Log 3 moods
        foreach (var (type, score) in new[] { ("happy", 9), ("sad", 3), ("neutral", 6) })
        {
            await _client.SendAsync(Authenticated(HttpMethod.Post, "/api/v1/mood", token,
                new { MoodType = type, MoodScore = score }));
        }

        var res  = await _client.SendAsync(Authenticated(HttpMethod.Get,
            "/api/v1/mood/insights?days=30", token));
        var body = await res.Content.ReadFromJsonAsync<MoodInsightsResponse>();

        body!.TotalLogs.Should().Be(3);
        body.AverageScore.Should().Be(6.0);
    }

    // ── Isolation between users ───────────────────────────────
    [Fact]
    public async Task MoodData_NotLeakedBetweenUsers()
    {
        var tokenA = await GetTokenAsync("moodA");
        var tokenB = await GetTokenAsync("moodB");

        // User A logs a mood
        await _client.SendAsync(Authenticated(HttpMethod.Post, "/api/v1/mood", tokenA,
            new { MoodType = "happy", MoodScore = 10 }));

        // User B's insights should still be empty
        var res  = await _client.SendAsync(Authenticated(HttpMethod.Get,
            "/api/v1/mood/insights?days=30", tokenB));
        var body = await res.Content.ReadFromJsonAsync<MoodInsightsResponse>();

        body!.TotalLogs.Should().Be(0);
    }
}
