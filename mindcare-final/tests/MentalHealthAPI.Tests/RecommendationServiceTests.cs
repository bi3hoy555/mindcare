// tests/MentalHealthAPI.Tests/RecommendationServiceTests.cs
using FluentAssertions;
using MentalHealthAPI.Services;

namespace MentalHealthAPI.Tests;

public class RecommendationServiceTests
{
    [Fact]
    public async Task Generate_FirstTime_Creates5Recs()
    {
        var db  = TestDbFactory.Create();
        var svc = new RecommendationService(db);

        await svc.GenerateAsync(1);
        var recs = await svc.GetAsync(1);

        recs.Count.Should().Be(5);
    }

    [Fact]
    public async Task Generate_Twice_NoDuplicates()
    {
        var db  = TestDbFactory.Create();
        var svc = new RecommendationService(db);

        await svc.GenerateAsync(1);
        await svc.GenerateAsync(1);
        var recs = await svc.GetAsync(1);

        recs.Select(r => r.Title).Distinct().Count().Should().Be(recs.Count);
    }

    [Fact]
    public async Task MarkRead_SetsIsReadTrue()
    {
        var db  = TestDbFactory.Create();
        var svc = new RecommendationService(db);

        await svc.GenerateAsync(1);
        var recs = await svc.GetAsync(1);
        var id = recs.First().Id;

        await svc.MarkReadAsync(1, id);
        var updated = await svc.GetAsync(1);

        updated.First(r => r.Id == id).IsRead.Should().BeTrue();
    }

    [Fact]
    public async Task Get_IsolatedByUser()
    {
        var db  = TestDbFactory.Create();
        var svc = new RecommendationService(db);

        await svc.GenerateAsync(1);
        var user2Recs = await svc.GetAsync(2);

        user2Recs.Should().BeEmpty();
    }
}
