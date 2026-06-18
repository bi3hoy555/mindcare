// Services/ChatService.cs
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.EntityFrameworkCore;
using MentalHealthAPI.Data;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Models;

namespace MentalHealthAPI.Services;

public interface IChatService
{
    Task<ChatSessionDto>  StartSessionAsync(int userId, StartSessionRequest req);
    Task<ChatMessageDto>  SendMessageAsync(int userId, int sessionId, SendMessageRequest req);
    Task<List<ChatSessionDto>> GetSessionsAsync(int userId);
    Task<ChatSessionDto>  GetSessionAsync(int userId, int sessionId);
}

public class ChatService(AppDbContext db, IAiService ai) : IChatService
{
    public async Task<ChatSessionDto> StartSessionAsync(int userId, StartSessionRequest req)
    {
        var session = new ChatSession { UserId = userId, Title = req.Title };
        db.ChatSessions.Add(session);
        await db.SaveChangesAsync();
        return new ChatSessionDto(session.Id, session.Title, true, session.StartedAt, []);
    }

    public async Task<ChatMessageDto> SendMessageAsync(int userId, int sessionId, SendMessageRequest req)
    {
        var session = await db.ChatSessions
            .Include(s => s.Messages)
            .FirstOrDefaultAsync(s => s.Id == sessionId && s.UserId == userId)
            ?? throw new KeyNotFoundException("الجلسة غير موجودة");

        // Save user message
        var userMsg = new ChatMessage
        {
            SessionId = sessionId,
            Role      = "user",
            Content   = req.Content,
        };
        db.ChatMessages.Add(userMsg);
        await db.SaveChangesAsync();

        // Build history for AI (last 10 messages)
        var history = session.Messages
            .OrderByDescending(m => m.SentAt).Take(10)
            .OrderBy(m => m.SentAt)
            .Select(m => new { role = m.Role, content = m.Content })
            .ToList();

        // Call AI service
        var aiResult = await ai.ChatAsync(req.Content, history.Cast<object>().ToList());

        // Detect emotion on user message
        var emotion = await ai.DetectEmotionAsync(req.Content);

        // Save assistant reply
        var botMsg = new ChatMessage
        {
            SessionId       = sessionId,
            Role            = "assistant",
            Content         = aiResult.Reply,
            EmotionDetected = emotion?.DominantEmotion,
            ConfidenceScore = emotion?.ConfidenceScore,
            IsCrisis        = aiResult.IsCrisis,
        };
        db.ChatMessages.Add(botMsg);
        await db.SaveChangesAsync();

        return new ChatMessageDto(botMsg.Id, botMsg.Role, botMsg.Content,
            botMsg.EmotionDetected, botMsg.ConfidenceScore,
            botMsg.IsCrisis, botMsg.SentAt);
    }

    public async Task<List<ChatSessionDto>> GetSessionsAsync(int userId)
        => await db.ChatSessions
            .Where(s => s.UserId == userId)
            .OrderByDescending(s => s.StartedAt)
            .Select(s => new ChatSessionDto(s.Id, s.Title, s.IsActive, s.StartedAt, new List<ChatMessageDto>()))
            .ToListAsync();

    public async Task<ChatSessionDto> GetSessionAsync(int userId, int sessionId)
    {
        var s = await db.ChatSessions
            .Include(s => s.Messages.OrderBy(m => m.SentAt))
            .FirstOrDefaultAsync(s => s.Id == sessionId && s.UserId == userId)
            ?? throw new KeyNotFoundException("الجلسة غير موجودة");

        var msgs = s.Messages.Select(m =>
            new ChatMessageDto(m.Id, m.Role, m.Content,
                m.EmotionDetected, m.ConfidenceScore, m.IsCrisis, m.SentAt)).ToList();
        return new ChatSessionDto(s.Id, s.Title, s.IsActive, s.StartedAt, msgs);
    }
}

// ═══════════════════════════════════════════════
// Services/AiService.cs  — HTTP Client for Python AI
// ═══════════════════════════════════════════════
public record AiChatResult(string Reply, bool IsCrisis);
public record AiEmotionResult(string DominantEmotion, double ConfidenceScore,
    Dictionary<string,double> AllScores, string Sentiment, double SentimentScore);

public record AiRecommendationItem(string Type, string Title, string Description, string Genre, double Rating, string ReasonAr);

public interface IAiService
{
    Task<AiChatResult>    ChatAsync(string message, List<object> history);
    Task<AiEmotionResult?> DetectEmotionAsync(string text);
    Task<AiEmotionResult?> AnalyzeSentimentAsync(string text, object? faceData = null);
    Task<List<AiRecommendationItem>> GetRecommendationsAsync(string mood, string type = "all", int limit = 5);
}

public class AiService(HttpClient http) : IAiService
{
    public async Task<AiChatResult> ChatAsync(string message, List<object> history)
    {
        var res = await http.PostAsJsonAsync("/api/v1/chat", new { message, history });
        if (!res.IsSuccessStatusCode)
            return new AiChatResult("عذراً، حدث خطأ في خدمة الذكاء الاصطناعي.", false);

        var data = await res.Content.ReadFromJsonAsync<JsonElement>();
        return new AiChatResult(
            data.GetProperty("reply").GetString() ?? "",
            data.TryGetProperty("is_crisis", out var c) && c.GetBoolean()
        );
    }

    public async Task<AiEmotionResult?> DetectEmotionAsync(string text)
    {
        try
        {
            var res  = await http.PostAsJsonAsync("/api/v1/emotion/detect", new { text });
            var data = await res.Content.ReadFromJsonAsync<JsonElement>();
            return ParseEmotion(data);
        }
        catch { return null; }
    }

    public async Task<AiEmotionResult?> AnalyzeSentimentAsync(string text, object? faceData = null)
    {
        try
        {
            var res  = await http.PostAsJsonAsync("/emotion/sentiment", new { text, face_data = faceData });
            var data = await res.Content.ReadFromJsonAsync<JsonElement>();
            return ParseEmotion(data);
        }
        catch { return null; }
    }

    private static AiEmotionResult ParseEmotion(JsonElement d)
    {
        var scores = new Dictionary<string, double>();
        if (d.TryGetProperty("all_scores", out var sc))
            foreach (var p in sc.EnumerateObject())
                scores[p.Name] = p.Value.GetDouble();

        return new AiEmotionResult(
            DominantEmotion: d.GetProperty("dominant_emotion").GetString() ?? "",
            ConfidenceScore: d.GetProperty("confidence_score").GetDouble(),
            AllScores:       scores,
            Sentiment:       d.TryGetProperty("sentiment", out var s) ? s.GetString()! : "neutral",
            SentimentScore:  d.TryGetProperty("sentiment_score", out var ss) ? ss.GetDouble() : 0
        );
    }

    public async Task<List<AiRecommendationItem>> GetRecommendationsAsync(string mood, string type = "all", int limit = 5)
    {
        try
        {
            var url  = $"/api/v1/recommendations?mood={mood}&type={type}&limit={limit}";
            var res  = await http.GetAsync(url);
            if (!res.IsSuccessStatusCode) return [];

            var data  = await res.Content.ReadFromJsonAsync<JsonElement>();
            var items = data.GetProperty("items");
            var result = new List<AiRecommendationItem>();

            foreach (var item in items.EnumerateArray())
            {
                result.Add(new AiRecommendationItem(
                    Type:        item.GetProperty("type").GetString()        ?? "",
                    Title:       item.GetProperty("title").GetString()       ?? "",
                    Description: item.GetProperty("description").GetString() ?? "",
                    Genre:       item.GetProperty("genre").GetString()       ?? "",
                    Rating:      item.TryGetProperty("rating", out var r) ? r.GetDouble() : 0,
                    ReasonAr:    item.GetProperty("reason_ar").GetString()   ?? ""
                ));
            }
            return result;
        }
        catch { return []; }
    }
}

// ═══════════════════════════════════════════════
// Services/DetoxService.cs
// ═══════════════════════════════════════════════
public interface IDetoxService
{
    Task<DetoxSummaryDto> GetSummaryAsync(int userId);
    Task CreatePlanAsync(int userId, CreateDetoxPlanRequest req);
    Task LogDayAsync(int userId, LogDetoxRequest req);
}

public class DetoxService(AppDbContext db) : IDetoxService
{
    public async Task CreatePlanAsync(int userId, CreateDetoxPlanRequest req)
    {
        // Deactivate old plans
        var old = await db.DetoxPlans.Where(p => p.UserId == userId && p.IsActive).ToListAsync();
        old.ForEach(p => p.IsActive = false);

        db.DetoxPlans.Add(new DetoxPlan {
            UserId          = userId,
            DailyScreenGoal = req.DailyScreenGoal,
            BreakInterval   = req.BreakInterval,
            StartDate       = req.StartDate,
        });
        await db.SaveChangesAsync();
    }

    public async Task LogDayAsync(int userId, LogDetoxRequest req)
    {
        var plan = await db.DetoxPlans
            .FirstOrDefaultAsync(p => p.UserId == userId && p.IsActive)
            ?? throw new InvalidOperationException("لا يوجد خطة تحديد detox نشطة");

        // Prevent duplicate log for the same day
        var exists = await db.DetoxLogs.AnyAsync(l =>
            l.UserId == userId && l.LogDate == req.LogDate);
        if (exists)
            throw new InvalidOperationException("تم تسجيل هذا اليوم مسبقاً");

        db.DetoxLogs.Add(new DetoxLog {
            PlanId         = plan.Id,
            UserId         = userId,
            LogDate        = req.LogDate,
            ScreenMinutes  = req.ScreenMinutes,
            BreaksTaken    = req.BreaksTaken,
            OfflineActivity= req.OfflineActivity,
            Notes          = req.Notes,
        });
        await db.SaveChangesAsync();
    }

    public async Task<DetoxSummaryDto> GetSummaryAsync(int userId)
    {
        var plan = await db.DetoxPlans
            .Include(p => p.Logs.OrderByDescending(l => l.LogDate).Take(14))
            .FirstOrDefaultAsync(p => p.UserId == userId && p.IsActive);

        if (plan == null)
            return new DetoxSummaryDto(0, 0, 0, 0, []);

        var logs    = plan.Logs.ToList();
        var avg     = logs.Any() ? logs.Average(l => l.ScreenMinutes) : 0;
        var achieved = logs.Count(l => l.ScreenMinutes <= plan.DailyScreenGoal);
        var recent  = logs.Select(l => new DetoxLogDto(
            l.LogDate, l.ScreenMinutes, l.BreaksTaken,
            l.ScreenMinutes <= plan.DailyScreenGoal, l.OfflineActivity)).ToList();

        return new DetoxSummaryDto(plan.DailyScreenGoal, Math.Round(avg, 0),
            achieved, logs.Count, recent);
    }
}
