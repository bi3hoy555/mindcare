// Models/User.cs
namespace MentalHealthAPI.Models;

public class User
{
    public int Id { get; set; }
    public string FullName { get; set; } = string.Empty;
    public string Email { get; set; } = string.Empty;
    public string PasswordHash { get; set; } = string.Empty;
    public DateTime? DateOfBirth { get; set; }
    public string? Gender { get; set; }
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;
    public DateTime UpdatedAt { get; set; } = DateTime.UtcNow;
    public bool IsActive { get; set; } = true;
    public string? AvatarUrl { get; set; }
    public string? RefreshToken { get; set; }
    public DateTime? RefreshTokenExpiry { get; set; }
    public string? AnthropicApiKey { get; set; }

    // Navigation
    public ICollection<MoodLog> MoodLogs { get; set; } = [];
    public ICollection<AssessmentResult> AssessmentResults { get; set; } = [];
    public ICollection<ChatSession> ChatSessions { get; set; } = [];
    public ICollection<EmotionAnalysis> EmotionAnalyses { get; set; } = [];
    public ICollection<Recommendation> Recommendations { get; set; } = [];
    public ICollection<DetoxPlan> DetoxPlans { get; set; } = [];
}

// ─────────────────────────────────────────────
public class MoodLog
{
    public int Id { get; set; }
    public int UserId { get; set; }
    public string MoodType { get; set; } = string.Empty;  // happy/sad/anxious/stressed/neutral
    public byte MoodScore { get; set; }                    // 1-10
    public string? Notes { get; set; }
    public string? Tags { get; set; }
    public DateTime LoggedAt { get; set; } = DateTime.UtcNow;
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

    public User User { get; set; } = null!;
}

// ─────────────────────────────────────────────
public class AssessmentType
{
    public int Id { get; set; }
    public string Code { get; set; } = string.Empty;
    public string Name { get; set; } = string.Empty;
    public string? Description { get; set; }
    public int TotalItems { get; set; }
    public int MaxScore { get; set; }
    public bool IsActive { get; set; } = true;

    public ICollection<AssessmentResult> Results { get; set; } = [];
}

public class AssessmentResult
{
    public int Id { get; set; }
    public int UserId { get; set; }
    public int AssessmentTypeId { get; set; }
    public int TotalScore { get; set; }
    public string SeverityLevel { get; set; } = string.Empty;
    public string Answers { get; set; } = "[]";  // JSON
    public string? SubScores { get; set; }        // JSON for DASS21
    public DateTime TakenAt { get; set; } = DateTime.UtcNow;

    public User User { get; set; } = null!;
    public AssessmentType AssessmentType { get; set; } = null!;
}

// ─────────────────────────────────────────────
public class ChatSession
{
    public int Id { get; set; }
    public int UserId { get; set; }
    public string? Title { get; set; }
    public DateTime StartedAt { get; set; } = DateTime.UtcNow;
    public DateTime? EndedAt { get; set; }
    public bool IsActive { get; set; } = true;

    public User User { get; set; } = null!;
    public ICollection<ChatMessage> Messages { get; set; } = [];
}

public class ChatMessage
{
    public int Id { get; set; }
    public int SessionId { get; set; }
    public string Role { get; set; } = string.Empty;  // user / assistant
    public string Content { get; set; } = string.Empty;
    public string? EmotionDetected { get; set; }
    public double? ConfidenceScore { get; set; }
    public bool IsCrisis { get; set; } = false;
    public DateTime SentAt { get; set; } = DateTime.UtcNow;

    public ChatSession Session { get; set; } = null!;
}

// ─────────────────────────────────────────────
public class EmotionAnalysis
{
    public int Id { get; set; }
    public int UserId { get; set; }
    public string InputText { get; set; } = string.Empty;
    public string DominantEmotion { get; set; } = string.Empty;
    public double ConfidenceScore { get; set; }
    public string AllScores { get; set; } = "{}";  // JSON
    public string Sentiment { get; set; } = string.Empty;
    public double SentimentScore { get; set; }
    public DateTime AnalyzedAt { get; set; } = DateTime.UtcNow;

    public User User { get; set; } = null!;
}

// ─────────────────────────────────────────────
public class Recommendation
{
    public int Id { get; set; }
    public int UserId { get; set; }
    public string Category { get; set; } = string.Empty;
    public string Title { get; set; } = string.Empty;
    public string? Description { get; set; }
    public string? ResourceUrl { get; set; }
    public string? BasedOn { get; set; }
    public bool IsRead { get; set; } = false;
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

    public User User { get; set; } = null!;
}

// ─────────────────────────────────────────────
public class DetoxPlan
{
    public int Id { get; set; }
    public int UserId { get; set; }
    public int DailyScreenGoal { get; set; }
    public int BreakInterval { get; set; }
    public DateOnly StartDate { get; set; }
    public DateOnly? EndDate { get; set; }
    public bool IsActive { get; set; } = true;
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

    public User User { get; set; } = null!;
    public ICollection<DetoxLog> Logs { get; set; } = [];
}

public class DetoxLog
{
    public int Id { get; set; }
    public int PlanId { get; set; }
    public int UserId { get; set; }
    public DateOnly LogDate { get; set; }
    public int ScreenMinutes { get; set; }
    public int BreaksTaken { get; set; }
    public string? OfflineActivity { get; set; }
    public string? Notes { get; set; }
    public DateTime CreatedAt { get; set; } = DateTime.UtcNow;

    public DetoxPlan Plan { get; set; } = null!;
}
