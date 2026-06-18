// Services/MoodService.cs
using Microsoft.EntityFrameworkCore;
using MentalHealthAPI.Data;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Models;

namespace MentalHealthAPI.Services;

public interface IMoodService
{
    Task<MoodLogDto>     LogMoodAsync(int userId, LogMoodRequest req);
    Task<MoodInsightDto> GetInsightsAsync(int userId, int days = 30);
    Task<List<MoodLogDto>> GetHistoryAsync(int userId, int page = 1, int size = 20);
}

public class MoodService(AppDbContext db) : IMoodService
{
    public async Task<MoodLogDto> LogMoodAsync(int userId, LogMoodRequest req)
    {
        var log = new MoodLog
        {
            UserId    = userId,
            MoodType  = req.MoodType,
            MoodScore = req.MoodScore,
            Notes     = req.Notes,
            Tags      = req.Tags,
        };
        db.MoodLogs.Add(log);
        await db.SaveChangesAsync();
        return ToDto(log);
    }

    public async Task<MoodInsightDto> GetInsightsAsync(int userId, int days = 30)
    {
        var since = DateTime.UtcNow.AddDays(-days);
        var logs  = await db.MoodLogs
            .Where(m => m.UserId == userId && m.LoggedAt >= since)
            .OrderByDescending(m => m.LoggedAt)
            .ToListAsync();

        if (!logs.Any())
            return new MoodInsightDto(0, "neutral", 0, [], []);

        var avgScore  = logs.Average(m => m.MoodScore);
        var dist      = logs.GroupBy(m => m.MoodType)
                            .ToDictionary(g => g.Key, g => g.Count());
        var dominant  = dist.MaxBy(x => x.Value).Key;
        var recent    = logs.Take(7).Select(ToDto).ToList();

        return new MoodInsightDto(
            AverageScore:      Math.Round(avgScore, 1),
            DominantMood:      dominant,
            TotalLogs:         logs.Count,
            MoodDistribution:  dist,
            RecentLogs:        recent
        );
    }

    public async Task<List<MoodLogDto>> GetHistoryAsync(int userId, int page = 1, int size = 20)
        => await db.MoodLogs
            .Where(m => m.UserId == userId)
            .OrderByDescending(m => m.LoggedAt)
            .Skip((page - 1) * size).Take(size)
            .Select(m => ToDto(m))
            .ToListAsync();

    private static MoodLogDto ToDto(MoodLog m) =>
        new(m.Id, m.MoodType, m.MoodScore, m.Notes, m.Tags, m.LoggedAt);
}

// ═══════════════════════════════════════════════
// Services/AssessmentService.cs
// ═══════════════════════════════════════════════
public interface IAssessmentService
{
    Task<AssessmentResultDto> SubmitAsync(int userId, SubmitAssessmentRequest req);
    Task<List<AssessmentResultDto>> GetHistoryAsync(int userId);
    Task<AssessmentResultDto?> GetLatestAsync(int userId, string code);
}

public class AssessmentService(AppDbContext db) : IAssessmentService
{
    // Scoring logic per assessment type
    private static (int score, string severity, string interpretation, Dictionary<string,int>? sub)
        Score(string code, int[] answers)
    {
        int total; string sev; string interp;
        Dictionary<string, int>? sub = null;

        switch (code.ToUpper())
        {
            case "PHQ9":
                total = answers.Sum();
                (sev, interp) = total switch {
                    <= 4  => ("minimal",  "لا يوجد اكتئاب تقريباً"),
                    <= 9  => ("mild",     "اكتئاب خفيف"),
                    <= 14 => ("moderate", "اكتئاب متوسط"),
                    <= 19 => ("moderately-severe", "اكتئاب متوسط–حاد"),
                    _     => ("severe",   "اكتئاب حاد — يُنصح بمراجعة متخصص")
                };
                break;

            case "GAD7":
                total = answers.Sum();
                (sev, interp) = total switch {
                    <= 4  => ("minimal",  "لا يوجد قلق تقريباً"),
                    <= 9  => ("mild",     "قلق خفيف"),
                    <= 14 => ("moderate", "قلق متوسط"),
                    _     => ("severe",   "قلق حاد — يُنصح بمراجعة متخصص")
                };
                break;

            case "PSS10":
                // Reverse-score items 4,5,7,8 (0-indexed: 3,4,6,7)
                var pss = answers.ToArray();
                foreach (var i in new[] { 3, 4, 6, 7 })
                    pss[i] = 4 - pss[i];
                total = pss.Sum();
                (sev, interp) = total switch {
                    <= 13 => ("low",      "ضغط منخفض"),
                    <= 26 => ("moderate", "ضغط متوسط"),
                    _     => ("high",     "ضغط مرتفع — يُنصح بممارسة تقنيات الاسترخاء")
                };
                break;

            case "DASS21":
                int d = 0, a = 0, s = 0;
                var dIdx = new[] { 2,4,9,12,15,16,20 };
                var aIdx = new[] { 1,3,6,8,14,18,19 };
                var sIdx = new[] { 0,5,7,10,11,13,17 };
                for (int i = 0; i < answers.Length; i++) {
                    if (dIdx.Contains(i)) d += answers[i];
                    else if (aIdx.Contains(i)) a += answers[i];
                    else s += answers[i];
                }
                d *= 2; a *= 2; s *= 2;  // multiply by 2 for DASS42 equivalent
                total = d + a + s;
                sub   = new() { ["depression"]=d, ["anxiety"]=a, ["stress"]=s };
                sev   = d >= 28 || a >= 20 || s >= 34 ? "severe" : "moderate";
                interp = $"اكتئاب: {d} | قلق: {a} | ضغط: {s}";
                break;

            case "UCLA3":
                total = answers.Sum();
                (sev, interp) = total switch {
                    <= 4 => ("low",    "شعور منخفض بالوحدة"),
                    <= 6 => ("moderate","شعور متوسط بالوحدة"),
                    _    => ("high",   "شعور مرتفع بالوحدة")
                };
                break;

            default:
                total = answers.Sum();
                sev = "unknown"; interp = "";
                break;
        }

        return (total, sev, interp, sub);
    }

    public async Task<AssessmentResultDto> SubmitAsync(int userId, SubmitAssessmentRequest req)
    {
        var type = await db.AssessmentTypes
            .FirstOrDefaultAsync(t => t.Code == req.Code.ToUpper())
            ?? throw new KeyNotFoundException($"نوع التقييم '{req.Code}' غير موجود");

        var (total, sev, interp, sub) = Score(req.Code, req.Answers);

        var result = new AssessmentResult
        {
            UserId           = userId,
            AssessmentTypeId = type.Id,
            TotalScore       = total,
            SeverityLevel    = sev,
            Answers          = System.Text.Json.JsonSerializer.Serialize(req.Answers),
            SubScores        = sub is null ? null : System.Text.Json.JsonSerializer.Serialize(sub),
        };
        db.AssessmentResults.Add(result);
        await db.SaveChangesAsync();

        return new AssessmentResultDto(result.Id, type.Code, type.Name,
            total, type.MaxScore, sev, interp, sub, result.TakenAt);
    }

    public async Task<List<AssessmentResultDto>> GetHistoryAsync(int userId)
        => await db.AssessmentResults
            .Include(r => r.AssessmentType)
            .Where(r => r.UserId == userId)
            .OrderByDescending(r => r.TakenAt)
            .Select(r => new AssessmentResultDto(
                r.Id, r.AssessmentType.Code, r.AssessmentType.Name,
                r.TotalScore, r.AssessmentType.MaxScore, r.SeverityLevel,
                "", null, r.TakenAt))
            .ToListAsync();

    public async Task<AssessmentResultDto?> GetLatestAsync(int userId, string code)
        => await db.AssessmentResults
            .Include(r => r.AssessmentType)
            .Where(r => r.UserId == userId && r.AssessmentType.Code == code.ToUpper())
            .OrderByDescending(r => r.TakenAt)
            .Select(r => new AssessmentResultDto(
                r.Id, r.AssessmentType.Code, r.AssessmentType.Name,
                r.TotalScore, r.AssessmentType.MaxScore, r.SeverityLevel,
                "", null, r.TakenAt))
            .FirstOrDefaultAsync();
}

// ═══════════════════════════════════════════════
// Services/RecommendationService.cs
// ═══════════════════════════════════════════════
public interface IRecommendationService
{
    Task GenerateAsync(int userId);
    Task<List<RecommendationDto>> GetAsync(int userId, int page = 1, int size = 20);
    Task MarkReadAsync(int userId, int id);
}

public class RecommendationService(AppDbContext db, IAiService ai) : IRecommendationService
{
    // Rule-based pool (exercises, tips, activities — always local)
    private static readonly List<(string cat, string title, string desc, string? url)> Pool =
    [
        ("exercise","تمرين التنفس العميق","خصص 5 دقائق يومياً للتنفس من البطن — يقلل الضغط فوراً",null),
        ("exercise","تأمل الماسكان","جلسة تأمل 10 دقائق تساعد على تهدئة الجهاز العصبي",null),
        ("tip","قاعدة 5-4-3-2-1","عند القلق: سمّ 5 أشياء تراها، 4 تلمسها، 3 تسمعها، 2 تشمها، 1 تذوقها",null),
        ("tip","يوميات الامتنان","اكتب 3 أشياء تشعر بالامتنان لها كل ليلة قبل النوم",null),
        ("activity","المشي في الطبيعة","30 دقيقة مشي يومياً تُحسّن المزاج بنسبة 40%",null),
        ("activity","الرسم أو التلوين","نشاط إبداعي يساعد على التعبير عن المشاعر",null),
    ];

    public async Task GenerateAsync(int userId)
    {
        // Avoid duplicates — check existing
        var existing = await db.Recommendations
            .Where(r => r.UserId == userId)
            .Select(r => r.Title)
            .ToListAsync();

        // Determine dominant mood from last 7 days
        var since        = DateTime.UtcNow.AddDays(-7);
        var recentMoods  = await db.MoodLogs
            .Where(m => m.UserId == userId && m.LoggedAt >= since)
            .ToListAsync();

        var dominantMood = recentMoods.Any()
            ? recentMoods.GroupBy(m => m.MoodType).MaxBy(g => g.Count())?.Key ?? "neutral"
            : "neutral";

        var newRecs = new List<Recommendation>();

        // 1. Local pool (exercises, tips, activities)
        var filtered = dominantMood is "anxious" or "stressed"
            ? Pool.Where(p => p.cat is "exercise" or "tip")
            : Pool.AsEnumerable();

        newRecs.AddRange(
            filtered
                .Where(p => !existing.Contains(p.title))
                .OrderBy(_ => Guid.NewGuid())
                .Take(3)
                .Select(p => new Recommendation {
                    UserId      = userId,
                    Category    = p.cat,
                    Title       = p.title,
                    Description = p.desc,
                    ResourceUrl = p.url,
                    BasedOn     = dominantMood
                })
        );

        // 2. AI-powered movies from dataset (3 movies)
        var movies = await ai.GetRecommendationsAsync(dominantMood, "movie", 3);
        newRecs.AddRange(
            movies
                .Where(m => !existing.Contains(m.Title))
                .Select(m => new Recommendation {
                    UserId      = userId,
                    Category    = "movie",
                    Title       = m.Title,
                    Description = $"{m.ReasonAr} | {m.Genre} | ⭐ {m.Rating:F1}",
                    ResourceUrl = null,
                    BasedOn     = dominantMood
                })
        );

        // 3. AI-powered books from dataset (2 books)
        var books = await ai.GetRecommendationsAsync(dominantMood, "book", 2);
        newRecs.AddRange(
            books
                .Where(b => !existing.Contains(b.Title))
                .Select(b => new Recommendation {
                    UserId      = userId,
                    Category    = "book",
                    Title       = b.Title,
                    Description = $"{b.ReasonAr} | {b.Genre} | ⭐ {b.Rating:F1}",
                    ResourceUrl = null,
                    BasedOn     = dominantMood
                })
        );

        if (newRecs.Count > 0)
        {
            db.Recommendations.AddRange(newRecs);
            await db.SaveChangesAsync();
        }
    }

    public async Task<List<RecommendationDto>> GetAsync(int userId, int page = 1, int size = 20)
        => await db.Recommendations
            .Where(r => r.UserId == userId)
            .OrderByDescending(r => r.CreatedAt)
            .Skip((page - 1) * size).Take(size)
            .Select(r => new RecommendationDto(
                r.Id, r.Category, r.Title, r.Description,
                r.ResourceUrl, r.IsRead, r.CreatedAt))
            .ToListAsync();

    public async Task MarkReadAsync(int userId, int id)
    {
        var rec = await db.Recommendations
            .FirstOrDefaultAsync(r => r.Id == id && r.UserId == userId);
        if (rec != null) { rec.IsRead = true; await db.SaveChangesAsync(); }
    }
}
