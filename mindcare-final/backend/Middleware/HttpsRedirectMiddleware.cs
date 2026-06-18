// Middleware/HttpsRedirectMiddleware.cs
using Microsoft.AspNetCore.Http;

namespace MentalHealthAPI.Middleware;

/// <summary>
/// Enforces HTTPS in production by redirecting HTTP requests.
/// In development, adds HSTS-related headers for awareness.
/// </summary>
public class HttpsEnforcementMiddleware(RequestDelegate next, IWebHostEnvironment env, ILogger<HttpsEnforcementMiddleware> logger)
{
    public async Task InvokeAsync(HttpContext ctx)
    {
        if (!env.IsDevelopment() && !ctx.Request.IsHttps)
        {
            var httpsUrl = "https://" + ctx.Request.Host + ctx.Request.Path + ctx.Request.QueryString;
            logger.LogWarning("HTTP request redirected to HTTPS: {Path}", ctx.Request.Path);
            ctx.Response.Redirect(httpsUrl, permanent: true);
            return;
        }

        // Add HSTS header in production (nginx/proxy should also set this)
        if (!env.IsDevelopment())
        {
            ctx.Response.Headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains";
        }

        await next(ctx);
    }
}
