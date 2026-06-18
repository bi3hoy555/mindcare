// Controllers/AuthController.cs
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.RateLimiting;
using MentalHealthAPI.Data;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Services;

namespace MentalHealthAPI.Controllers;

[ApiController]
[Route("api/v1/[controller]")]
[EnableRateLimiting("auth")]
public class AuthController(IAuthService auth) : ControllerBase
{
    [HttpPost("register")]
    public async Task<IActionResult> Register(RegisterRequest req)
    {
        try   { return Ok(await auth.RegisterAsync(req)); }
        catch (InvalidOperationException ex) { return Conflict(new { error = ex.Message }); }
    }

    [HttpPost("login")]
    public async Task<IActionResult> Login(LoginRequest req)
    {
        try   { return Ok(await auth.LoginAsync(req)); }
        catch (UnauthorizedAccessException ex) { return Unauthorized(new { error = ex.Message }); }
    }

    [HttpPost("refresh")]
    public async Task<IActionResult> Refresh(RefreshTokenRequest req)
    {
        try   { return Ok(await auth.RefreshTokenAsync(req.RefreshToken)); }
        catch (UnauthorizedAccessException ex) { return Unauthorized(new { error = ex.Message }); }
    }

    [HttpPost("logout"), Authorize]
    public async Task<IActionResult> Logout()
    {
        await auth.RevokeTokenAsync(GetUserId());
        return NoContent();
    }

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}

// ─────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
public class MoodController(IMoodService mood) : ControllerBase
{
    [HttpPost]
    public async Task<IActionResult> Log(LogMoodRequest req)
        => Ok(await mood.LogMoodAsync(GetUserId(), req));

    [HttpGet("insights")]
    public async Task<IActionResult> Insights([FromQuery] int days = 30)
        => Ok(await mood.GetInsightsAsync(GetUserId(), days));

    [HttpGet("history")]
    public async Task<IActionResult> History([FromQuery] int page = 1, [FromQuery] int size = 20)
        => Ok(await mood.GetHistoryAsync(GetUserId(), page, size));

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}

// ─────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
public class AssessmentController(IAssessmentService svc) : ControllerBase
{
    [HttpPost("submit")]
    public async Task<IActionResult> Submit(SubmitAssessmentRequest req)
    {
        try   { return Ok(await svc.SubmitAsync(GetUserId(), req)); }
        catch (KeyNotFoundException ex) { return NotFound(new { error = ex.Message }); }
    }

    [HttpGet("history")]
    public async Task<IActionResult> History()
        => Ok(await svc.GetHistoryAsync(GetUserId()));

    [HttpGet("latest/{code}")]
    public async Task<IActionResult> Latest(string code)
    {
        var result = await svc.GetLatestAsync(GetUserId(), code);
        return result is null ? NotFound() : Ok(result);
    }

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}

// ─────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
public class ChatController(IChatService chat) : ControllerBase
{
    [HttpPost("sessions")]
    public async Task<IActionResult> StartSession(StartSessionRequest req)
        => Ok(await chat.StartSessionAsync(GetUserId(), req));

    [HttpGet("sessions")]
    public async Task<IActionResult> GetSessions()
        => Ok(await chat.GetSessionsAsync(GetUserId()));

    [HttpGet("sessions/{id:int}")]
    public async Task<IActionResult> GetSession(int id)
    {
        try   { return Ok(await chat.GetSessionAsync(GetUserId(), id)); }
        catch (KeyNotFoundException) { return NotFound(); }
    }

    [HttpPost("sessions/{id:int}/messages")]
    public async Task<IActionResult> Send(int id, SendMessageRequest req)
    {
        try   { return Ok(await chat.SendMessageAsync(GetUserId(), id, req)); }
        catch (KeyNotFoundException) { return NotFound(); }
    }

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}

// ─────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
public class EmotionController(IAiService ai, MentalHealthAPI.Data.AppDbContext db) : ControllerBase
{
    [HttpPost("detect")]
    public async Task<IActionResult> Detect(AnalyzeEmotionRequest req)
    {
        var result = await ai.DetectEmotionAsync(req.Text);
        if (result is null) return StatusCode(503, new { error = "خدمة AI غير متاحة حالياً" });

        // Persist
        db.EmotionAnalyses.Add(new MentalHealthAPI.Models.EmotionAnalysis {
            UserId          = GetUserId(),
            InputText       = req.Text,
            DominantEmotion = result.DominantEmotion,
            ConfidenceScore = result.ConfidenceScore,
            AllScores       = System.Text.Json.JsonSerializer.Serialize(result.AllScores),
            Sentiment       = result.Sentiment,
            SentimentScore  = result.SentimentScore,
        });
        await db.SaveChangesAsync();

        return Ok(result);
    }

    [HttpPost("sentiment")]
    public async Task<IActionResult> Sentiment([FromBody] dynamic body)
    {
        string text = body.GetProperty("text").GetString();
        var result = await ai.AnalyzeSentimentAsync(text);
        return result is null ? StatusCode(503) : Ok(result);
    }

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}

// ─────────────────────────────────────────────
// ── Settings ──────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
   public class SettingsController(MentalHealthAPI.Data.AppDbContext db) : ControllerBase {  
    private int UserId => int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);

    [HttpGet("apikey")]
    public async Task<IActionResult> GetApiKey()
    {
        var user = await db.Users.FindAsync(UserId);
        if (user is null) return Unauthorized();
        return Ok(new ApiKeyDto(HasKey: !string.IsNullOrEmpty(user.AnthropicApiKey)));
    }

    [HttpPost("apikey")]
    public async Task<IActionResult> SaveApiKey([FromBody] SaveApiKeyRequest req)
    {
        var user = await db.Users.FindAsync(UserId);
        if (user is null) return Unauthorized();
        user.AnthropicApiKey = req.ApiKey.Trim();
        user.UpdatedAt = DateTime.UtcNow;
        await db.SaveChangesAsync();
        return Ok(new { message = "تم حفظ المفتاح بنجاح" });
    }

    [HttpDelete("apikey")]
    public async Task<IActionResult> DeleteApiKey()
    {
        var user = await db.Users.FindAsync(UserId);
        if (user is null) return Unauthorized();
        user.AnthropicApiKey = null;
        user.UpdatedAt = DateTime.UtcNow;
        await db.SaveChangesAsync();
        return Ok(new { message = "تم حذف المفتاح" });
    }
}

// ─────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
public class RecommendationController(IRecommendationService svc) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> Get([FromQuery] int page = 1, [FromQuery] int size = 20)
        => Ok(await svc.GetAsync(GetUserId(), page, size));

    [HttpPost("generate")]
    public async Task<IActionResult> Generate()
    {
        await svc.GenerateAsync(GetUserId());
        return Ok(await svc.GetAsync(GetUserId()));
    }

    [HttpPatch("{id:int}/read")]
    public async Task<IActionResult> MarkRead(int id)
    {
        await svc.MarkReadAsync(GetUserId(), id);
        return NoContent();
    }

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}

// ─────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
public class DetoxController(IDetoxService detox) : ControllerBase
{
    [HttpPost("plan")]
    public async Task<IActionResult> CreatePlan(CreateDetoxPlanRequest req)
    {
        await detox.CreatePlanAsync(GetUserId(), req);
        return Ok(new { message = "تم إنشاء خطة الـ Digital Detox" });
    }

    [HttpPost("log")]
    public async Task<IActionResult> Log(LogDetoxRequest req)
    {
        try
        {
            await detox.LogDayAsync(GetUserId(), req);
            return Ok(new { message = "تم تسجيل اليوم بنجاح" });
        }
        catch (InvalidOperationException ex) { return BadRequest(new { error = ex.Message }); }
    }

    [HttpGet("summary")]
    public async Task<IActionResult> Summary()
        => Ok(await detox.GetSummaryAsync(GetUserId()));

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}

// ─────────────────────────────────────────────
[ApiController]
[Route("api/v1/[controller]")]
[Authorize]
public class DashboardController(
    IMoodService mood,
    IAssessmentService assess,
    IRecommendationService recs,
    IDetoxService detox,
    MentalHealthAPI.Data.AppDbContext db) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> Get()
    {
        int uid = GetUserId();
        var user = await db.Users.FindAsync(uid);
        if (user is null) return Unauthorized();

        var profile      = new UserProfileDto(user.Id, user.FullName, user.Email, user.Gender, user.AvatarUrl, user.CreatedAt);
        var moodInsight  = await mood.GetInsightsAsync(uid, 30);
        var assessHistory= await assess.GetHistoryAsync(uid);
        var recommendations = await recs.GetAsync(uid);
        var detoxSummary = await detox.GetSummaryAsync(uid);

        return Ok(new DashboardDto(
            profile, moodInsight,
            assessHistory.Take(3).ToList(),
            recommendations.Take(5).ToList(),
            detoxSummary
        ));
    }

    private int GetUserId() =>
        int.Parse(User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)!.Value);
}
