// tests/MentalHealthAPI.Tests/TestDbFactory.cs
using Microsoft.EntityFrameworkCore;
using MentalHealthAPI.Data;

namespace MentalHealthAPI.Tests;

/// <summary>
/// Creates a fresh in-memory EF Core DB for each test.
/// </summary>
public static class TestDbFactory
{
    public static AppDbContext Create(string? name = null)
    {
        var options = new DbContextOptionsBuilder<AppDbContext>()
            .UseInMemoryDatabase(name ?? Guid.NewGuid().ToString())
            .Options;

        var ctx = new AppDbContext(options);
        ctx.Database.EnsureCreated();
        SeedAssessmentTypes(ctx);
        return ctx;
    }

    private static void SeedAssessmentTypes(AppDbContext ctx)
    {
        if (ctx.AssessmentTypes.Any()) return;
        ctx.AssessmentTypes.AddRange(
            new Models.AssessmentType { Id=1, Code="PHQ9",  Name="PHQ-9",  TotalItems=9,  MaxScore=27 },
            new Models.AssessmentType { Id=2, Code="GAD7",  Name="GAD-7",  TotalItems=7,  MaxScore=21 },
            new Models.AssessmentType { Id=3, Code="PSS10", Name="PSS-10", TotalItems=10, MaxScore=40 },
            new Models.AssessmentType { Id=4, Code="DASS21",Name="DASS-21",TotalItems=21, MaxScore=63 },
            new Models.AssessmentType { Id=5, Code="UCLA3", Name="UCLA-3", TotalItems=3,  MaxScore=9  }
        );
        ctx.SaveChanges();
    }
}
