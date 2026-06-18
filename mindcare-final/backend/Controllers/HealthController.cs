// Controllers/HealthController.cs
using Microsoft.AspNetCore.Mvc;

namespace MentalHealthAPI.Controllers;

[ApiController]
[Route("health")]
public class HealthController : ControllerBase
{
    [HttpGet]
    public IActionResult Get() => Ok(new
    {
        status    = "healthy",
        timestamp = DateTime.UtcNow,
        service   = "MentalHealthAPI"
    });
}
