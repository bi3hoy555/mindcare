// tests/MentalHealthAPI.Tests/AssessmentServiceTests.cs
using FluentAssertions;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Services;

namespace MentalHealthAPI.Tests;

public class AssessmentServiceTests
{
    // ── PHQ-9 ─────────────────────────────────────────────────
    [Fact]
    public async Task Submit_PHQ9_MinimalScore_ReturnsSeverityMinimal()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        var result = await svc.SubmitAsync(1, new SubmitAssessmentRequest("PHQ9",
            new[] { 0, 0, 0, 0, 0, 0, 0, 0, 0 }));  // total = 0

        result.SeverityLevel.Should().Be("minimal");
        result.TotalScore.Should().Be(0);
    }

    [Fact]
    public async Task Submit_PHQ9_SevereScore_ReturnsSeveritySevere()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        var result = await svc.SubmitAsync(1, new SubmitAssessmentRequest("PHQ9",
            new[] { 3, 3, 3, 3, 3, 3, 3, 3, 3 }));  // total = 27

        result.SeverityLevel.Should().Be("severe");
        result.TotalScore.Should().Be(27);
    }

    [Fact]
    public async Task Submit_PHQ9_ModerateSevereRange_CorrectSeverity()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        // Total 15 = moderate-severe (15–19)
        var result = await svc.SubmitAsync(1, new SubmitAssessmentRequest("PHQ9",
            new[] { 2, 2, 2, 2, 2, 1, 1, 1, 1 }));  // total = 14.. let's use 15

        // Use exactly 15
        var r2 = await svc.SubmitAsync(1, new SubmitAssessmentRequest("PHQ9",
            new[] { 2, 2, 2, 2, 2, 2, 1, 1, 1 }));  // total = 15

        r2.SeverityLevel.Should().Be("moderately-severe");
    }

    // ── GAD-7 ─────────────────────────────────────────────────
    [Fact]
    public async Task Submit_GAD7_MildRange_ReturnsMild()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        // Total = 7 = mild (5-9)
        var result = await svc.SubmitAsync(1, new SubmitAssessmentRequest("GAD7",
            new[] { 1, 1, 1, 1, 1, 1, 1 }));  // total = 7

        result.SeverityLevel.Should().Be("mild");
    }

    // ── PSS-10 reverse scoring ────────────────────────────────
    [Fact]
    public async Task Submit_PSS10_ReverseScoredCorrectly()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        // Items at index 3,4,6,7 are reverse-scored (4-x)
        // All zeros → regular items = 0, reverse items = 4 each → total = 16
        var result = await svc.SubmitAsync(1, new SubmitAssessmentRequest("PSS10",
            new[] { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 }));

        // 4 reverse items × 4 = 16
        result.TotalScore.Should().Be(16);
    }

    // ── DASS-21 sub-scores ────────────────────────────────────
    [Fact]
    public async Task Submit_DASS21_ReturnsThreeSubScores()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        var result = await svc.SubmitAsync(1, new SubmitAssessmentRequest("DASS21",
            Enumerable.Repeat(0, 21).ToArray()));

        result.SubScores.Should().NotBeNull();
        result.SubScores!.Should().ContainKeys("depression", "anxiety", "stress");
    }

    // ── UCLA-3 ────────────────────────────────────────────────
    [Fact]
    public async Task Submit_UCLA3_HighScore_ReturnsHighLoneliness()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        var result = await svc.SubmitAsync(1, new SubmitAssessmentRequest("UCLA3",
            new[] { 3, 3, 3 }));  // total = 9

        result.SeverityLevel.Should().Be("high");
    }

    // ── History & isolation ───────────────────────────────────
    [Fact]
    public async Task GetHistory_ReturnsOnlyUserOwnResults()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        await svc.SubmitAsync(1, new SubmitAssessmentRequest("PHQ9", Enumerable.Repeat(1, 9).ToArray()));
        await svc.SubmitAsync(2, new SubmitAssessmentRequest("GAD7", Enumerable.Repeat(1, 7).ToArray()));

        var user1History = await svc.GetHistoryAsync(1);
        var user2History = await svc.GetHistoryAsync(2);

        user1History.Should().HaveCount(1);
        user2History.Should().HaveCount(1);
        user1History[0].AssessmentCode.Should().Be("PHQ9");
        user2History[0].AssessmentCode.Should().Be("GAD7");
    }

    [Fact]
    public async Task GetLatest_ReturnsNullForUnknownCode()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        var result = await svc.GetLatestAsync(1, "PHQ9");

        result.Should().BeNull();
    }

    [Fact]
    public async Task GetLatest_ReturnsLatestAfterMultipleSubmissions()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        await svc.SubmitAsync(1, new SubmitAssessmentRequest("PHQ9", Enumerable.Repeat(0, 9).ToArray()));
        await svc.SubmitAsync(1, new SubmitAssessmentRequest("PHQ9", Enumerable.Repeat(3, 9).ToArray()));

        var latest = await svc.GetLatestAsync(1, "PHQ9");

        latest.Should().NotBeNull();
        latest!.TotalScore.Should().Be(27);  // latest = all 3s
    }

    [Fact]
    public async Task Submit_UnknownCode_ThrowsKeyNotFoundException()
    {
        var db  = TestDbFactory.Create();
        var svc = new AssessmentService(db);

        await svc.Invoking(s => s.SubmitAsync(1,
                new SubmitAssessmentRequest("UNKNOWN", new[] { 1, 2, 3 })))
            .Should().ThrowAsync<KeyNotFoundException>();
    }
}
