// tests/MentalHealthAPI.Tests/DetoxServiceTests.cs
using FluentAssertions;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Services;

namespace MentalHealthAPI.Tests;

public class DetoxServiceTests
{
    private static CreateDetoxPlanRequest MakePlan(int goal = 120, int interval = 60)
        => new(DailyScreenGoal: goal, BreakInterval: interval, StartDate: DateOnly.FromDateTime(DateTime.UtcNow));

    private static LogDetoxRequest MakeLog(DateOnly? date = null, int minutes = 90)
        => new(
            LogDate:         date ?? DateOnly.FromDateTime(DateTime.UtcNow),
            ScreenMinutes:   minutes,
            BreaksTaken:     3,
            OfflineActivity: "قراءة",
            Notes:           null
        );

    // ── Create plan ───────────────────────────────────────────
    [Fact]
    public async Task CreatePlan_NewUser_CreatesActivePlan()
    {
        var db  = TestDbFactory.Create();
        var svc = new DetoxService(db);

        await svc.CreatePlanAsync(1, MakePlan(120));

        db.DetoxPlans.Count(p => p.UserId == 1 && p.IsActive).Should().Be(1);
    }

    [Fact]
    public async Task CreatePlan_Twice_OnlyOneActivePlan()
    {
        var db  = TestDbFactory.Create();
        var svc = new DetoxService(db);

        await svc.CreatePlanAsync(1, MakePlan(120));
        await svc.CreatePlanAsync(1, MakePlan(60));   // new plan should deactivate old

        db.DetoxPlans.Count(p => p.UserId == 1 && p.IsActive).Should().Be(1);
        db.DetoxPlans.Count(p => p.UserId == 1).Should().Be(2);
    }

    // ── Log day ───────────────────────────────────────────────
    [Fact]
    public async Task LogDay_WithActivePlan_Persists()
    {
        var db  = TestDbFactory.Create();
        var svc = new DetoxService(db);

        await svc.CreatePlanAsync(1, MakePlan(120));
        await svc.LogDayAsync(1, MakeLog(minutes: 90));

        db.DetoxLogs.Count(l => l.UserId == 1).Should().Be(1);
    }

    [Fact]
    public async Task LogDay_NoPlan_ThrowsInvalidOperation()
    {
        var db  = TestDbFactory.Create();
        var svc = new DetoxService(db);

        await svc.Invoking(s => s.LogDayAsync(1, MakeLog()))
            .Should().ThrowAsync<InvalidOperationException>();
    }

    [Fact]
    public async Task LogDay_DuplicateSameDate_ThrowsInvalidOperation()
    {
        var db  = TestDbFactory.Create();
        var svc = new DetoxService(db);
        var date = DateOnly.FromDateTime(DateTime.UtcNow);

        await svc.CreatePlanAsync(1, MakePlan(120));
        await svc.LogDayAsync(1, MakeLog(date, minutes: 90));

        await svc.Invoking(s => s.LogDayAsync(1, MakeLog(date, minutes: 100)))
            .Should().ThrowAsync<InvalidOperationException>()
            .WithMessage("*مسبقاً*");
    }

    // ── Summary ───────────────────────────────────────────────
    [Fact]
    public async Task GetSummary_NoPlan_ReturnsEmptySummary()
    {
        var db  = TestDbFactory.Create();
        var svc = new DetoxService(db);

        var summary = await svc.GetSummaryAsync(1);

        summary.DailyGoal.Should().Be(0);
        summary.TotalDaysTracked.Should().Be(0);
    }

    [Fact]
    public async Task GetSummary_GoalMetDays_CountedCorrectly()
    {
        var db  = TestDbFactory.Create();
        var svc = new DetoxService(db);
        var today     = DateOnly.FromDateTime(DateTime.UtcNow);
        var yesterday = today.AddDays(-1);

        await svc.CreatePlanAsync(1, MakePlan(goal: 120));
        await svc.LogDayAsync(1, MakeLog(today,     minutes: 90));   // ✓ under goal
        await svc.LogDayAsync(1, MakeLog(yesterday, minutes: 150));  // ✗ over goal

        var summary = await svc.GetSummaryAsync(1);

        summary.GoalAchievedDays.Should().Be(1);
        summary.TotalDaysTracked.Should().Be(2);
    }
}
