// tests/MentalHealthAPI.Tests/MoodServiceTests.cs
using FluentAssertions;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Services;

namespace MentalHealthAPI.Tests;

public class MoodServiceTests
{
    // ── LogMood ───────────────────────────────────────────────
    [Fact]
    public async Task LogMood_ValidRequest_PersistsAndReturnsDto()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        var result = await svc.LogMoodAsync(1, new LogMoodRequest("happy", 8, "يوم رائع", null));

        result.MoodType.Should().Be("happy");
        result.MoodScore.Should().Be(8);
        db.MoodLogs.Count().Should().Be(1);
    }

    [Fact]
    public async Task LogMood_MultipleEntries_AllPersisted()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        await svc.LogMoodAsync(1, new LogMoodRequest("happy",   9, null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("anxious", 4, null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("neutral", 6, null, null));

        db.MoodLogs.Count().Should().Be(3);
    }

    [Fact]
    public async Task LogMood_NotesAndTags_StoredCorrectly()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        var result = await svc.LogMoodAsync(1, new LogMoodRequest("stressed", 3, "امتحانات", "work,study"));

        result.Notes.Should().Be("امتحانات");
        result.Tags.Should().Be("work,study");
    }

    // ── Insights ──────────────────────────────────────────────
    [Fact]
    public async Task GetInsights_NoLogs_ReturnsZeroInsight()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        var result = await svc.GetInsightsAsync(99, 30);

        result.TotalLogs.Should().Be(0);
        result.AverageScore.Should().Be(0);
    }

    [Fact]
    public async Task GetInsights_WithLogs_CorrectAverage()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        await svc.LogMoodAsync(1, new LogMoodRequest("happy",   10, null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("sad",     4,  null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("neutral", 7,  null, null));

        var insight = await svc.GetInsightsAsync(1, 30);

        insight.TotalLogs.Should().Be(3);
        insight.AverageScore.Should().Be(7.0);  // (10+4+7)/3
    }

    [Fact]
    public async Task GetInsights_DominantMood_CorrectlyDetected()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        await svc.LogMoodAsync(1, new LogMoodRequest("happy", 8, null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("happy", 9, null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("sad",   3, null, null));

        var insight = await svc.GetInsightsAsync(1, 30);

        insight.DominantMood.Should().Be("happy");
    }

    [Fact]
    public async Task GetInsights_MoodDistribution_CountsCorrectly()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        await svc.LogMoodAsync(1, new LogMoodRequest("happy",   8, null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("happy",   7, null, null));
        await svc.LogMoodAsync(1, new LogMoodRequest("anxious", 4, null, null));

        var insight = await svc.GetInsightsAsync(1, 30);

        insight.MoodDistribution["happy"].Should().Be(2);
        insight.MoodDistribution["anxious"].Should().Be(1);
    }

    [Fact]
    public async Task GetInsights_IsolatedByUser()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        await svc.LogMoodAsync(1, new LogMoodRequest("happy", 9, null, null));
        await svc.LogMoodAsync(2, new LogMoodRequest("sad",   2, null, null));

        var insight1 = await svc.GetInsightsAsync(1, 30);
        var insight2 = await svc.GetInsightsAsync(2, 30);

        insight1.TotalLogs.Should().Be(1);
        insight2.TotalLogs.Should().Be(1);
        insight1.DominantMood.Should().Be("happy");
        insight2.DominantMood.Should().Be("sad");
    }

    // ── History ───────────────────────────────────────────────
    [Fact]
    public async Task GetHistory_Pagination_Works()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        for (int i = 0; i < 25; i++)
            await svc.LogMoodAsync(1, new LogMoodRequest("neutral", 5, null, null));

        var page1 = await svc.GetHistoryAsync(1, page: 1, size: 20);
        var page2 = await svc.GetHistoryAsync(1, page: 2, size: 20);

        page1.Count.Should().Be(20);
        page2.Count.Should().Be(5);
    }

    [Fact]
    public async Task GetHistory_IsolatedByUser()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        await svc.LogMoodAsync(1, new LogMoodRequest("happy", 9, null, null));
        await svc.LogMoodAsync(2, new LogMoodRequest("sad",   3, null, null));

        var hist1 = await svc.GetHistoryAsync(1, 1, 20);
        var hist2 = await svc.GetHistoryAsync(2, 1, 20);

        hist1.Should().HaveCount(1);
        hist2.Should().HaveCount(1);
    }

    [Fact]
    public async Task GetHistory_OrderedByLoggedAtDescending()
    {
        var db  = TestDbFactory.Create();
        var svc = new MoodService(db);

        await svc.LogMoodAsync(1, new LogMoodRequest("happy",   9, "first",  null));
        await Task.Delay(5);  // ensure time ordering
        await svc.LogMoodAsync(1, new LogMoodRequest("anxious", 4, "second", null));

        var history = await svc.GetHistoryAsync(1, 1, 20);

        history[0].Notes.Should().Be("second");  // latest first
        history[1].Notes.Should().Be("first");
    }
}
