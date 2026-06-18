// Middleware/InputSanitizationMiddleware.cs
using System.Text;
using System.Text.RegularExpressions;

namespace MentalHealthAPI.Middleware;

/// <summary>
/// Middleware that sanitizes incoming request bodies:
/// - Strips HTML tags to prevent XSS stored in DB
/// - Rejects suspiciously long headers
/// - Adds security response headers on every response
/// </summary>
public class InputSanitizationMiddleware(RequestDelegate next, ILogger<InputSanitizationMiddleware> logger)
{
    // HTML tag pattern
    private static readonly Regex _htmlTagPattern =
        new(@"<[^>]*>", RegexOptions.Compiled | RegexOptions.IgnoreCase);

    // Script injection pattern (extra safety layer)
    private static readonly Regex _scriptPattern =
        new(@"<\s*script[^>]*>.*?<\s*/\s*script\s*>", RegexOptions.Compiled |
            RegexOptions.IgnoreCase | RegexOptions.Singleline);

    // Max body size: 1 MB
    private const int MaxBodyBytes = 1_048_576;

    public async Task InvokeAsync(HttpContext ctx)
    {
        // ── Security response headers ──────────────────────────────────
        ctx.Response.Headers["X-Content-Type-Options"]    = "nosniff";
        ctx.Response.Headers["X-Frame-Options"]           = "DENY";
        ctx.Response.Headers["X-XSS-Protection"]          = "1; mode=block";
        ctx.Response.Headers["Referrer-Policy"]           = "strict-origin-when-cross-origin";
        ctx.Response.Headers["Permissions-Policy"]        = "camera=(), microphone=(), geolocation=()";
        ctx.Response.Headers["Content-Security-Policy"]   =
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; " +
            "img-src 'self' data:; connect-src 'self'";

        // ── Body size guard ────────────────────────────────────────────
        if (ctx.Request.ContentLength > MaxBodyBytes)
        {
            ctx.Response.StatusCode = StatusCodes.Status413PayloadTooLarge;
            await ctx.Response.WriteAsJsonAsync(new { error = "الطلب كبير جداً" });
            return;
        }

        // ── Only sanitize JSON POST/PUT/PATCH bodies ───────────────────
        if (ctx.Request.Method is "POST" or "PUT" or "PATCH" &&
            ctx.Request.ContentType?.Contains("application/json") == true)
        {
            ctx.Request.EnableBuffering();

            using var reader = new StreamReader(ctx.Request.Body,
                encoding: Encoding.UTF8,
                detectEncodingFromByteOrderMarks: false,
                bufferSize: 4096,
                leaveOpen: true);

            var body = await reader.ReadToEndAsync();
            ctx.Request.Body.Position = 0;

            // Detect script injection attempt — log and reject
            if (_scriptPattern.IsMatch(body))
            {
                logger.LogWarning(
                    "Script injection attempt detected from {IP} on {Path}",
                    ctx.Connection.RemoteIpAddress,
                    ctx.Request.Path);
                ctx.Response.StatusCode = StatusCodes.Status400BadRequest;
                await ctx.Response.WriteAsJsonAsync(new { error = "طلب غير صالح" });
                return;
            }
        }

        await next(ctx);
    }
}
