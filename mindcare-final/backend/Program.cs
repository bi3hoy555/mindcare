using Microsoft.AspNetCore.RateLimiting;
using MentalHealthAPI.Middleware;
// Program.cs
using System.Text;
using Microsoft.AspNetCore.Authentication.JwtBearer;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;
using Microsoft.OpenApi.Models;
using Serilog;
using Serilog.Events;
using MentalHealthAPI.Data;
using MentalHealthAPI.Services;

// ══════════════════════════════════════════════
//  SERILOG — Bootstrap logger (before DI is ready)
// ══════════════════════════════════════════════
Log.Logger = new LoggerConfiguration()
    .MinimumLevel.Override("Microsoft", LogEventLevel.Warning)
    .MinimumLevel.Override("Microsoft.Hosting.Lifetime", LogEventLevel.Information)
    .Enrich.FromLogContext()
    .Enrich.WithEnvironmentName()
    .Enrich.WithThreadId()
    .WriteTo.Console(
        outputTemplate: "[{Timestamp:HH:mm:ss} {Level:u3}] {SourceContext}: {Message:lj}{NewLine}{Exception}")
    .CreateBootstrapLogger();

try
{
    Log.Information("=== Mental Health API — Starting up ===");

    var builder = WebApplication.CreateBuilder(args);
    var cfg     = builder.Configuration;

    // ── Serilog full config (reads from appsettings) ──────────
    builder.Host.UseSerilog((ctx, services, loggerConfig) => loggerConfig
        .ReadFrom.Configuration(ctx.Configuration)
        .ReadFrom.Services(services)
        .Enrich.FromLogContext()
        .Enrich.WithEnvironmentName()
        .Enrich.WithThreadId()
        .WriteTo.Console(
            outputTemplate: "[{Timestamp:HH:mm:ss} {Level:u3}] {SourceContext}: {Message:lj}{NewLine}{Exception}")
        .WriteTo.File(
            path:           "logs/app-.log",
            rollingInterval: RollingInterval.Day,
            retainedFileCountLimit: 14,
            outputTemplate: "{Timestamp:yyyy-MM-dd HH:mm:ss.fff} [{Level:u3}] {SourceContext} | " +
                            "ReqId={RequestId} | {Message:lj}{NewLine}{Exception}")
    );

    // ── Database ──────────────────────────────────────────────
    builder.Services.AddDbContext<AppDbContext>(opt =>
        opt.UseSqlServer(cfg.GetConnectionString("DefaultConnection")));

    // ── JWT Auth ──────────────────────────────────────────────
    // Priority: environment variable JwtSettings__SecretKey → appsettings.Development.json → fail fast
    var jwtSecret = cfg["JwtSettings:SecretKey"];

    if (string.IsNullOrWhiteSpace(jwtSecret))
        throw new InvalidOperationException(
            "JWT secret key is not configured. " +
            "Set the environment variable JwtSettings__SecretKey (or JWT_SECRET via docker-compose), " +
            "or add it to appsettings.Development.json for local development.");

    if (jwtSecret.Length < 32)
        throw new InvalidOperationException(
            "JWT secret key is too short. Minimum 32 characters required (64+ recommended).");

    var jwtKey = Encoding.UTF8.GetBytes(jwtSecret);
    builder.Services.AddAuthentication(JwtBearerDefaults.AuthenticationScheme)
        .AddJwtBearer(opt => {
            opt.TokenValidationParameters = new TokenValidationParameters {
                ValidateIssuerSigningKey = true,
                IssuerSigningKey         = new SymmetricSecurityKey(jwtKey),
                ValidateIssuer           = true,
                ValidIssuer              = cfg["JwtSettings:Issuer"],
                ValidateAudience         = true,
                ValidAudience            = cfg["JwtSettings:Audience"],
                ValidateLifetime         = true,
                ClockSkew                = TimeSpan.Zero
            };
            opt.Events = new JwtBearerEvents
            {
                OnAuthenticationFailed = ctx => {
                    Log.Warning("JWT auth failed for {Path}: {Error}",
                        ctx.Request.Path, ctx.Exception.Message);
                    return Task.CompletedTask;
                }
            };
        });
    builder.Services.AddAuthorization();

    // ── CORS ──────────────────────────────────────────────────
    var origins = cfg.GetSection("AllowedOrigins").Get<string[]>();
    var isDev   = builder.Environment.IsDevelopment();
    builder.Services.AddCors(opt =>
        opt.AddPolicy("Frontend", p => {
            if (isDev)
                p.AllowAnyOrigin().AllowAnyHeader().AllowAnyMethod();
            else
                p.WithOrigins(origins ?? [])
                 .AllowAnyHeader()
                 .AllowAnyMethod()
                 .AllowCredentials();
        }));

    // ── HTTP Client for AI service ────────────────────────────
    builder.Services.AddHttpClient<IAiService, AiService>(c => {
        c.BaseAddress = new Uri(cfg["AiService:BaseUrl"]!);
        c.Timeout     = TimeSpan.FromSeconds(30);
    });

    // ── Services (DI) ─────────────────────────────────────────
    builder.Services.AddScoped<IAuthService,           AuthService>();
    builder.Services.AddScoped<IMoodService,           MoodService>();
    builder.Services.AddScoped<IAssessmentService,     AssessmentService>();
    builder.Services.AddScoped<IChatService,           ChatService>();
    builder.Services.AddScoped<IRecommendationService, RecommendationService>();
    builder.Services.AddScoped<IDetoxService,          DetoxService>();

    // ── Swagger ───────────────────────────────────────────────
    builder.Services.AddEndpointsApiExplorer();
    builder.Services.AddSwaggerGen(c => {
        c.SwaggerDoc("v1", new OpenApiInfo { Title = "Mental Health API 🔮", Version = "v1" });
        c.AddSecurityDefinition("Bearer", new OpenApiSecurityScheme {
            Type   = SecuritySchemeType.Http,
            Scheme = "bearer",
            BearerFormat = "JWT",
            Description  = "أدخل JWT token هنا"
        });
        c.AddSecurityRequirement(new OpenApiSecurityRequirement {{
            new OpenApiSecurityScheme {
                Reference = new OpenApiReference { Type = ReferenceType.SecurityScheme, Id = "Bearer" }
            }, []
        }});
    });

    builder.Services.AddControllers();

    // ── Rate Limiting ──────────────────────────────────────────────────
    builder.Services.AddRateLimiter(options =>
    {
        options.AddFixedWindowLimiter("auth", opt =>
        {
            opt.PermitLimit  = 5;
            opt.Window       = TimeSpan.FromMinutes(1);
            opt.QueueLimit   = 0;
        });
        options.RejectionStatusCode = 429;
    });

    // ══════════════════════════════════════════
    var app = builder.Build();

    // ── Request logging middleware ────────────
    app.UseSerilogRequestLogging(opts =>
    {
        opts.MessageTemplate =
            "HTTP {RequestMethod} {RequestPath} → {StatusCode} ({Elapsed:0.0}ms)";
        opts.GetLevel = (ctx, elapsed, ex) =>
            ex != null || ctx.Response.StatusCode >= 500
                ? LogEventLevel.Error
                : ctx.Response.StatusCode >= 400
                    ? LogEventLevel.Warning
                    : LogEventLevel.Information;
        opts.EnrichDiagnosticContext = (diag, ctx) =>
        {
            diag.Set("RequestHost",  ctx.Request.Host.Value);
            diag.Set("RequestScheme", ctx.Request.Scheme);
            diag.Set("UserAgent", ctx.Request.Headers.UserAgent.ToString());
            if (ctx.User.Identity?.IsAuthenticated == true)
                diag.Set("UserId", ctx.User.FindFirst(
                    System.Security.Claims.ClaimTypes.NameIdentifier)?.Value);
        };
    });

    // Auto-migrate on startup
    using (var scope = app.Services.CreateScope())
    {
        var db = scope.ServiceProvider.GetRequiredService<AppDbContext>();
        await db.Database.MigrateAsync();
        Log.Information("Database migration completed");
    }

    app.UseSwagger();
    app.UseSwaggerUI(c => c.SwaggerEndpoint("/swagger/v1/swagger.json", "Mental Health API v1"));

    // ── Security middleware pipeline (order matters) ──────────
    app.UseMiddleware<InputSanitizationMiddleware>();   // 1. Security headers + XSS guard
   // app.UseMiddleware<HttpsEnforcementMiddleware>();    // 2. HTTPS redirect in production
    app.UseMiddleware<GlobalExceptionMiddleware>();     // 3. Catch all unhandled exceptions
    app.UseCors("Frontend");
    app.UseRateLimiter();
    app.UseAuthentication();
    app.UseAuthorization();
    app.MapControllers();

    Log.Information("=== API ready — listening on {Urls} ===", string.Join(", ", app.Urls));
    await app.RunAsync();
}
catch (Exception ex)
{
    Log.Fatal(ex, "Application terminated unexpectedly");
}
finally
{
    Log.CloseAndFlush();
}
