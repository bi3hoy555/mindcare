// Data/AppDbContext.cs
using Microsoft.EntityFrameworkCore;
using MentalHealthAPI.Models;

namespace MentalHealthAPI.Data;

public class AppDbContext(DbContextOptions<AppDbContext> options) : DbContext(options)
{
    public DbSet<User>             Users             => Set<User>();
    public DbSet<MoodLog>          MoodLogs          => Set<MoodLog>();
    public DbSet<AssessmentType>   AssessmentTypes   => Set<AssessmentType>();
    public DbSet<AssessmentResult> AssessmentResults => Set<AssessmentResult>();
    public DbSet<ChatSession>      ChatSessions      => Set<ChatSession>();
    public DbSet<ChatMessage>      ChatMessages      => Set<ChatMessage>();
    public DbSet<EmotionAnalysis>  EmotionAnalyses   => Set<EmotionAnalysis>();
    public DbSet<Recommendation>   Recommendations   => Set<Recommendation>();
    public DbSet<DetoxPlan>        DetoxPlans        => Set<DetoxPlan>();
    public DbSet<DetoxLog>         DetoxLogs         => Set<DetoxLog>();

    protected override void OnModelCreating(ModelBuilder b)
    {
        // User unique email
        b.Entity<User>().HasIndex(u => u.Email).IsUnique();

        // MoodLog
        b.Entity<MoodLog>()
            .HasOne(m => m.User).WithMany(u => u.MoodLogs)
            .HasForeignKey(m => m.UserId).OnDelete(DeleteBehavior.Cascade);

        // AssessmentResult
        b.Entity<AssessmentResult>()
            .HasOne(r => r.User).WithMany(u => u.AssessmentResults)
            .HasForeignKey(r => r.UserId).OnDelete(DeleteBehavior.Cascade);

        // ChatSession
        b.Entity<ChatSession>()
            .HasOne(s => s.User).WithMany(u => u.ChatSessions)
            .HasForeignKey(s => s.UserId).OnDelete(DeleteBehavior.Cascade);

        // ChatMessage
        b.Entity<ChatMessage>()
            .HasOne(m => m.Session).WithMany(s => s.Messages)
            .HasForeignKey(m => m.SessionId).OnDelete(DeleteBehavior.Cascade);

        // Seed AssessmentTypes
        b.Entity<AssessmentType>().HasData(
            new AssessmentType { Id=1, Code="PHQ9",  Name="PHQ-9 — مقياس الاكتئاب",           TotalItems=9,  MaxScore=27 },
            new AssessmentType { Id=2, Code="GAD7",  Name="GAD-7 — مقياس القلق",              TotalItems=7,  MaxScore=21 },
            new AssessmentType { Id=3, Code="PSS10", Name="PSS-10 — مقياس الضغط المُدرَك",    TotalItems=10, MaxScore=40 },
            new AssessmentType { Id=4, Code="DASS21",Name="DASS-21 — الاكتئاب والقلق والضغط", TotalItems=21, MaxScore=42 },
            new AssessmentType { Id=5, Code="UCLA3", Name="UCLA-3 — مقياس الوحدة",            TotalItems=3,  MaxScore=9  }
        );
    }
}
