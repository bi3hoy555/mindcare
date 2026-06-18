# services/addiction_service.py
"""
Mobile Addiction Analysis Service — Task 3 Integration
Computes a normalized addiction score + personalized Arabic advice.
"""
import random
import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

# ── Scoring constants (from Task_3 notebook) ──────────────────────────
BASELINES = [7.0,  2.5,  5.0,  15,   2.5,  2.0,  30]   # typical values
MAXVALS   = [14.0, 5.0,  12.0, 29.0, 5.0,  5.0,  59]   # upper bounds
WEIGHTS   = [0.28, 0.22, 0.10, 0.10, -0.15, 0.15, -0.05]


def _score(values: List[float]) -> float:
    s = 0.0
    for v, b, m, w in zip(values, BASELINES, MAXVALS, WEIGHTS):
        n = (v - b) / (m - b) if (m - b) else 0.0
        s += w * max(-1.0, min(1.0, n))
    return round(max(0.0, min(1.0, (s + 1) / 2)), 4)


# ── Advice pools (Arabic, mapped from Task_3 ADVICE_POOL) ──────────────
_SCREEN_GOOD = [
    "وقت الشاشة {v:.1f} ساعة — ممتاز! أنت في المنطقة الآمنة تماماً، استمر 💪",
    "{v:.1f} ساعة شاشة يومياً — مثالي. عيونك ودماغك بيشكروك!",
    "رائع، {v:.1f} ساعة هو مستوى صحي حقيقي. هذا النظام يحمي نومك وتركيزك.",
]
_SCREEN_WARN = [
    "وقت الشاشة {v:.1f} ساعة — مرتفع قليلاً. قاعدة 20-20-20: كل 20 دقيقة، انظر مسافة 20 قدم لـ 20 ثانية. الهدف: {target:.1f} ساعة.",
    "{v:.1f} ساعة فوق المثالي. قلل جلسة واحدة يومياً للوصول لـ {target:.1f} ساعة.",
    "شاشة {v:.1f} ساعة — فعّل حد يومي في إعدادات هاتفك. الهدف: {target:.1f} ساعة.",
]
_SCREEN_CRIT = [
    "🚨 {v:.1f} ساعة ({pct:.0f}٪ من ساعات يقظتك)! حدد تطبيقات حظر فورية. الهدف: {target:.1f} ساعة.",
    "تحذير: {v:.1f} ساعة يومياً مرتبطة بالاكتئاب وقلة التركيز. ابدأ 48 ساعة بدون سوشيال ميديا الآن.",
    "🔴 {v:.1f} ساعة شاشة = {pct:.0f}٪ من يومك! استخدم Screen Time أو Digital Wellbeing لوضع حد صارم.",
]

_SM_GOOD = [
    "سوشيال ميديا {v:.1f} ساعة — ضبط ممتاز. أنت لا تغذّي حلقة الدوبامين بشكل مفرط 🟢",
    "فقط {v:.1f} ساعة سوشيال — تحت المتوسط العالمي. هذا يحمي قدرة تركيزك.",
    "{v:.1f} ساعة سوشيال: أنت تستخدمه كأداة لا عادة. ممتاز!",
]
_SM_WARN = [
    "سوشيال ميديا {v:.1f} ساعة — مقبول لكن راقب نفسك. أوقف التشغيل التلقائي في كل التطبيقات.",
    "{v:.1f} ساعة — جرّب قاعدة: لا سوشيال قبل الساعة 12 ظهراً.",
    "سوشيال {v:.1f} ساعة: حدد جلستين ثابتتين يومياً بدل الدخول العشوائي.",
]
_SM_CRIT = [
    "🚨 سوشيال ميديا {v:.1f} ساعة — مرتفع جداً! احذف التطبيق من الشاشة الرئيسية لأسبوع تجريبي.",
    "سوشيال {v:.1f} ساعة يعني إعادة ترميز مراكز المكافأة في مخك. ابدأ بـ 30 دقيقة تقليل يومي.",
    "🔴 {v:.1f} ساعة سوشيال يومياً. الهدف الواقعي: 1.5 ساعة خلال أسبوعين.",
]

_PROD_HIGH = [
    "وقت الإنتاجية {v:.1f} ساعة — ممتاز! هذا الاستخدام الإيجابي يوازن وقت الشاشة الكلي ✅",
    "{v:.1f} ساعة إنتاجية — أنت تحوّل وقت الشاشة لقيمة حقيقية. أحسنت.",
]
_PROD_LOW = [
    "وقت الإنتاجية {v:.1f} ساعة منخفض. حاول تحويل 30 دقيقة من السوشيال لتطبيق تعليمي.",
    "{v:.1f} ساعة إنتاجية — زيادة هذا الرقم هو أسرع طريقة لتحسين جودة استخدامك.",
]

_GENERAL = [
    "ضع هاتفك خارج غرفة النوم — نومك سيتحسن خلال ٣ أيام.",
    "فعّل الوضع الرمادي لجعل الشاشة أقل إغراءً بصرياً.",
    "جرّب تحدي يوم كامل بدون سوشيال ميديا مرة أسبوعياً.",
    "الشحن خارج الغرفة = تقليل ٤٥ دقيقة شاشة صباحية تلقائياً.",
    "استبدل ٢٠ دقيقة تمرير الهاتف بنزهة قصيرة — فرق ضخم في المزاج.",
    "أوقف كل الإشعارات ما عدا المكالمات والرسائل المباشرة.",
    "ضع ساعة يدوية بدل الاعتماد على هاتفك لمعرفة الوقت.",
]


def _pick(pool: list, **kw) -> str:
    msg = random.choice(pool)
    try:
        return msg.format(**kw)
    except (KeyError, ValueError):
        return msg


def analyze_addiction(
    daily_screen_time: float,
    social_media_usage: float,
    total_app_usage: float,
    number_of_apps: int,
    productivity_usage: float,
    gaming_usage: float,
    age: int,
) -> Dict[str, Any]:
    values = [daily_screen_time, social_media_usage, total_app_usage,
              number_of_apps, productivity_usage, gaming_usage, age]
    score = _score(values)

    # ── Risk level ────────────────────────────────────────────────
    if score < 0.35:
        level, level_ar, color, emoji = "low",      "منخفض",  "#22c55e", "✅"
        summary = "استخدامك في النطاق الصحي تماماً! أنت تتحكم في شاشتك بشكل ممتاز 🎉"
    elif score < 0.65:
        level, level_ar, color, emoji = "moderate", "متوسط",  "#f59e0b", "⚠️"
        summary = "استخدامك مرتفع قليلاً عن المثالي — بعض تعديلات بسيطة ستحدث فرقاً كبيراً."
    else:
        level, level_ar, color, emoji = "high",     "مرتفع",  "#ef4444", "🚨"
        summary = "مستوى الإدمان الرقمي مرتفع. ننصحك بخطة تدريجية للتقليل مع دعم شخص مسؤول."

    # ── Personalized tips ─────────────────────────────────────────
    tips: List[str] = []

    # Screen time tip
    scr_cat    = 0 if daily_screen_time <= 6 else (1 if daily_screen_time <= 9 else 2)
    scr_target = round(max(3.0, daily_screen_time * 0.70), 1)
    scr_pct    = round((daily_screen_time / 16) * 100, 0)
    tips.append(_pick(
        [_SCREEN_GOOD, _SCREEN_WARN, _SCREEN_CRIT][scr_cat],
        v=daily_screen_time, target=scr_target, pct=scr_pct,
    ))

    # Social media tip
    sm_cat = 0 if social_media_usage <= 1.5 else (1 if social_media_usage <= 3.0 else 2)
    tips.append(_pick([_SM_GOOD, _SM_WARN, _SM_CRIT][sm_cat], v=social_media_usage))

    # Productivity tip
    tips.append(_pick(
        _PROD_HIGH if productivity_usage >= 2.0 else _PROD_LOW,
        v=productivity_usage,
    ))

    # General tip
    tips.append(random.choice(_GENERAL))

    return {
        "score":      score,
        "level":      level,
        "level_ar":   level_ar,
        "color":      color,
        "emoji":      emoji,
        "summary_ar": summary,
        "tips":       tips,
    }
