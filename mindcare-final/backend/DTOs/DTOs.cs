using System.ComponentModel.DataAnnotations;
// DTOs/AuthDTOs.cs
namespace MentalHealthAPI.DTOs;

// ── Auth ──────────────────────────────────────
public record RegisterRequest(
    [Required][StringLength(100, MinimumLength = 2)] string FullName,
    [Required][EmailAddress][StringLength(200)] string Email,
    [Required][StringLength(100, MinimumLength = 8)] string Password,
    DateTime? DateOfBirth,
    string? Gender
);

public record LoginRequest([Required][EmailAddress] string Email, [Required] string Password);

public record AuthResponse(
    int    UserId,
    string FullName,
    string Email,
    string AccessToken,
    string RefreshToken,
    DateTime ExpiresAt
);

public record RefreshTokenRequest(string RefreshToken);

// ── User ──────────────────────────────────────
public record UserProfileDto(
    int     Id,
    string  FullName,
    string  Email,
    string? Gender,
    string? AvatarUrl,
    DateTime CreatedAt
);

// ── Mood ──────────────────────────────────────
public record LogMoodRequest(
    [Required][StringLength(50)] string  MoodType,
    [Range(1, 10)] byte    MoodScore,
    [StringLength(1000)] string? Notes,
    [StringLength(200)] string? Tags
);

public record MoodLogDto(
    int     Id,
    string  MoodType,
    byte    MoodScore,
    string? Notes,
    string? Tags,
    DateTime LoggedAt
);

public record MoodInsightDto(
    double  AverageScore,
    string  DominantMood,
    int     TotalLogs,
    Dictionary<string, int> MoodDistribution,
    List<MoodLogDto> RecentLogs
);

// ── Assessment ────────────────────────────────
public record SubmitAssessmentRequest(
    string Code,
    int[]  Answers     // one answer per question
);

public record AssessmentResultDto(
    int    Id,
    string AssessmentCode,
    string AssessmentName,
    int    TotalScore,
    int    MaxScore,
    string SeverityLevel,
    string Interpretation,
    Dictionary<string, int>? SubScores,
    DateTime TakenAt
);

// ── Chat ──────────────────────────────────────
public record StartSessionRequest(string? Title);
public record SendMessageRequest([Required][StringLength(2000, MinimumLength = 1)] string Content);

public record ChatMessageDto(
    int     Id,
    string  Role,
    string  Content,
    string? EmotionDetected,
    double? ConfidenceScore,
    bool    IsCrisis,
    DateTime SentAt
);

public record ChatSessionDto(
    int    Id,
    string? Title,
    bool    IsActive,
    DateTime StartedAt,
    List<ChatMessageDto> Messages
);

// ── Emotion Analysis ──────────────────────────
public record AnalyzeEmotionRequest([Required][StringLength(2000, MinimumLength = 1)] string Text);

public record EmotionResultDto(
    int    Id,
    string DominantEmotion,
    double ConfidenceScore,
    Dictionary<string, double> AllScores,
    string Sentiment,
    double SentimentScore,
    DateTime AnalyzedAt
);

// ── Recommendations ───────────────────────────
public record RecommendationDto(
    int    Id,
    string Category,
    string Title,
    string? Description,
    string? ResourceUrl,
    bool   IsRead,
    DateTime CreatedAt
);

// ── Detox ─────────────────────────────────────
public record CreateDetoxPlanRequest(
    int    DailyScreenGoal,
    int    BreakInterval,
    DateOnly StartDate
);

public record LogDetoxRequest(
    DateOnly LogDate,
    int      ScreenMinutes,
    int      BreaksTaken,
    string?  OfflineActivity,
    string?  Notes
);

public record DetoxSummaryDto(
    int     DailyGoal,
    double  AverageScreenTime,
    int     GoalAchievedDays,
    int     TotalDaysTracked,
    List<DetoxLogDto> RecentLogs
);

public record DetoxLogDto(
    DateOnly LogDate,
    int      ScreenMinutes,
    int      BreaksTaken,
    bool     GoalMet,
    string?  OfflineActivity
);

// ── Dashboard ─────────────────────────────────
public record DashboardDto(
    UserProfileDto  User,
    MoodInsightDto  MoodInsight,
    List<AssessmentResultDto> RecentAssessments,
    List<RecommendationDto>   Recommendations,
    DetoxSummaryDto? DetoxSummary
);

public record SaveApiKeyRequest([Required] string ApiKey);
public record ApiKeyDto(bool HasKey);
