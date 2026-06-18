// Services/AuthService.cs
using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Text;
using Microsoft.EntityFrameworkCore;
using Microsoft.IdentityModel.Tokens;
using MentalHealthAPI.Data;
using MentalHealthAPI.DTOs;
using MentalHealthAPI.Models;

namespace MentalHealthAPI.Services;

public interface IAuthService
{
    Task<AuthResponse> RegisterAsync(RegisterRequest req);
    Task<AuthResponse> LoginAsync(LoginRequest req);
    Task<AuthResponse> RefreshTokenAsync(string refreshToken);
    Task RevokeTokenAsync(int userId);
}

public class AuthService(AppDbContext db, IConfiguration config) : IAuthService
{
    private readonly string _secretKey  = config["JwtSettings:SecretKey"]!;
    private readonly string _issuer     = config["JwtSettings:Issuer"]!;
    private readonly string _audience   = config["JwtSettings:Audience"]!;
    private readonly int    _expiryHours = int.Parse(config["JwtSettings:ExpiryHours"] ?? "24");

    // ── Register ───────────────────────────────
    public async Task<AuthResponse> RegisterAsync(RegisterRequest req)
    {
        // Check duplicate email
        if (await db.Users.AnyAsync(u => u.Email == req.Email.ToLower()))
            throw new InvalidOperationException("البريد الإلكتروني مستخدم بالفعل");

        // Password complexity check
        if (req.Password.Length < 8)
            throw new ArgumentException("كلمة المرور يجب أن تكون 8 أحرف على الأقل");
        if (!System.Text.RegularExpressions.Regex.IsMatch(req.Password, @"[A-Z]") ||
            !System.Text.RegularExpressions.Regex.IsMatch(req.Password, @"[0-9]"))
            throw new ArgumentException("كلمة المرور يجب أن تحتوي على حرف كبير ورقم على الأقل");

        var user = new User
        {
            FullName     = req.FullName.Trim(),
            Email        = req.Email.ToLower().Trim(),
            PasswordHash = BCrypt.Net.BCrypt.HashPassword(req.Password),
            DateOfBirth  = req.DateOfBirth,
            Gender       = req.Gender,
        };

        db.Users.Add(user);
        await db.SaveChangesAsync();

        return await GenerateTokenPairAsync(user);
    }

    // ── Login ──────────────────────────────────
    public async Task<AuthResponse> LoginAsync(LoginRequest req)
    {
        var user = await db.Users
            .FirstOrDefaultAsync(u => u.Email == req.Email.ToLower() && u.IsActive)
            ?? throw new UnauthorizedAccessException("البريد الإلكتروني أو كلمة المرور غير صحيحة");

        if (!BCrypt.Net.BCrypt.Verify(req.Password, user.PasswordHash))
            throw new UnauthorizedAccessException("البريد الإلكتروني أو كلمة المرور غير صحيحة");

        return await GenerateTokenPairAsync(user);
    }

    // ── Refresh ────────────────────────────────
    public async Task<AuthResponse> RefreshTokenAsync(string refreshToken)
    {
        var user = await db.Users
            .FirstOrDefaultAsync(u =>
                u.RefreshToken == HashToken(refreshToken) &&
                u.RefreshTokenExpiry > DateTime.UtcNow &&
                u.IsActive)
            ?? throw new UnauthorizedAccessException("Refresh token غير صالح أو منتهي");

        return await GenerateTokenPairAsync(user);
    }

    // ── Revoke ─────────────────────────────────
    public async Task RevokeTokenAsync(int userId)
    {
        var user = await db.Users.FindAsync(userId);
        if (user != null)
        {
            user.RefreshToken = null;
            user.RefreshTokenExpiry = null;
            await db.SaveChangesAsync();
        }
    }

    // ── Helpers ────────────────────────────────
    private async Task<AuthResponse> GenerateTokenPairAsync(User user)
    {
        var accessToken  = GenerateJwt(user);
        var refreshToken = GenerateRefreshToken();

        user.RefreshToken       = HashToken(refreshToken);  // store hash, never plain text
        user.RefreshTokenExpiry = DateTime.UtcNow.AddDays(7);
        user.UpdatedAt          = DateTime.UtcNow;
        await db.SaveChangesAsync();

        return new AuthResponse(
            UserId:       user.Id,
            FullName:     user.FullName,
            Email:        user.Email,
            AccessToken:  accessToken,
            RefreshToken: refreshToken,                     // send plain token to client
            ExpiresAt:    DateTime.UtcNow.AddHours(_expiryHours)
        );
    }

    private string GenerateJwt(User user)
    {
        var key     = new SymmetricSecurityKey(Encoding.UTF8.GetBytes(_secretKey));
        var creds   = new SigningCredentials(key, SecurityAlgorithms.HmacSha256);
        var claims  = new[]
        {
            new Claim(ClaimTypes.NameIdentifier, user.Id.ToString()),
            new Claim(ClaimTypes.Email,          user.Email),
            new Claim(ClaimTypes.Name,           user.FullName),
        };

        var token = new JwtSecurityToken(
            issuer:    _issuer,
            audience:  _audience,
            claims:    claims,
            expires:   DateTime.UtcNow.AddHours(_expiryHours),
            signingCredentials: creds
        );

        return new JwtSecurityTokenHandler().WriteToken(token);
    }

    private static string GenerateRefreshToken()
    {
        var bytes = RandomNumberGenerator.GetBytes(64);
        return Convert.ToBase64String(bytes);
    }

    private static string HashToken(string token)
    {
        var bytes = SHA256.HashData(Encoding.UTF8.GetBytes(token));
        return Convert.ToBase64String(bytes);
    }
}
