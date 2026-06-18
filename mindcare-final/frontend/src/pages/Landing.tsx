// src/pages/Landing.tsx
// ─────────────────────────────────────────────────────────────────────
//  MindCare — Landing / Home Page
//  صفحة الهبوط الرئيسية قبل دخول التطبيق
// ─────────────────────────────────────────────────────────────────────
import { Link } from 'react-router-dom'

// ── Feature cards data ────────────────────────────────────────────────
const FEATURES = [
  {
    icon: '💬',
    title: 'محادثة ذكية مع نور',
    desc: 'تحدث مع مساعدك النفسي المدعوم بالذكاء الاصطناعي في أي وقت وأي مكان.',
  },
  {
    icon: '📝',
    title: 'سجل المزاج اليومي',
    desc: 'تتبع مشاعرك يومياً وراقب التغيرات في حالتك النفسية عبر الزمن.',
  },
  {
    icon: '🧠',
    title: 'تحليل المشاعر بالذكاء الاصطناعي',
    desc: 'فهم عميق لمشاعرك واتجاهاتك النفسية بتقنية معالجة اللغة الطبيعية.',
  },
  {
    icon: '📋',
    title: 'تقييمات نفسية معتمدة',
    desc: 'مقاييس PHQ-9 وGAD-7 لتقييم حالتك النفسية بدقة واحترافية.',
  },
  {
    icon: '📊',
    title: 'إحصائيات ورسوم تفاعلية',
    desc: 'رسوم بيانية مفصّلة تُظهر تطورك وتساعدك على فهم أنماطك النفسية.',
  },
  {
    icon: '💡',
    title: 'توصيات مخصصة لك',
    desc: 'نصائح وأنشطة علاجية مقترحة بناءً على تحليل بياناتك الفعلية.',
  },
  {
    icon: '📵',
    title: 'خطة Digital Detox',
    desc: 'ابتعد عن الشاشات وفق خطة تدريجية مدروسة تناسب إيقاع حياتك.',
  },
  {
    icon: '🆘',
    title: 'دعم الأزمات النفسية',
    desc: 'موارد وخطوط دعم فورية متاحة دائماً حين تحتاجها.',
  },
]

// ── Steps ─────────────────────────────────────────────────────────────
const STEPS = [
  {
    num: '١',
    title: 'سجّل حسابك',
    desc: 'أنشئ حسابك المجاني في ثوانٍ — بلا بطاقة ائتمان.',
  },
  {
    num: '٢',
    title: 'أجب على التقييم المبدئي',
    desc: 'أخبرنا عن نفسك لنفهم احتياجاتك ونخصص تجربتك.',
  },
  {
    num: '٣',
    title: 'ابدأ رحلة التعافي',
    desc: 'احصل على دعم مخصص وتابع تقدمك يومياً.',
  },
]

// ── Tech stack ────────────────────────────────────────────────────────
const TECH_STACK = [
  { icon: '⚛️', name: 'React 18',       role: 'واجهة المستخدم' },
  { icon: '🖥️', name: 'ASP.NET Core 8', role: 'الخادم الخلفي' },
  { icon: '🐍', name: 'Python AI',       role: 'خدمة الذكاء الاصطناعي' },
  { icon: '🗄️', name: 'SQL Server',      role: 'قاعدة البيانات' },
  { icon: '🔄', name: 'GitHub CI/CD',    role: 'النشر التلقائي' },
]

// ─────────────────────────────────────────────────────────────────────
export default function Landing() {
  return (
    <div
      dir="rtl"
      style={{ fontFamily: "'Cairo', sans-serif", background: '#FBF9FF', minHeight: '100vh', overflowX: 'hidden' }}
    >

      {/* ── Keyframe animations ────────────────────────────────────── */}
      <style>{`
        @keyframes lp-breathe {
          0%, 100% { transform: translate(-50%, -50%) scale(0.93); opacity: 0.25; }
          50%       { transform: translate(-50%, -50%) scale(1.07); opacity: 0.65; }
        }
        @keyframes lp-fade-up {
          from { opacity: 0; transform: translateY(28px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        .lp-hero-content {
          animation: lp-fade-up 0.85s cubic-bezier(0.22, 1, 0.36, 1) both;
        }
        .lp-ring {
          position: absolute;
          border-radius: 50%;
          border: 1px solid rgba(199, 125, 255, 0.22);
          animation: lp-breathe 7s ease-in-out infinite;
          pointer-events: none;
        }
        .lp-card {
          transition: transform 0.22s ease, box-shadow 0.22s ease;
        }
        .lp-card:hover {
          transform: translateY(-5px);
          box-shadow: 0 14px 36px rgba(114, 9, 183, 0.13) !important;
        }
        .lp-btn-primary:hover   { opacity: 0.88; }
        .lp-btn-secondary:hover { background: rgba(255,255,255,0.18) !important; }
        .lp-nav-login:hover { background: rgba(114,9,183,0.07) !important; }
      `}</style>

      {/* ══════════════════════════════════════════════════════════════
          NAVBAR
      ══════════════════════════════════════════════════════════════ */}
      <nav
        aria-label="القائمة العلوية"
        style={{
          position: 'sticky',
          top: 0,
          zIndex: 50,
          background: 'rgba(251,249,255,0.88)',
          backdropFilter: 'blur(16px)',
          WebkitBackdropFilter: 'blur(16px)',
          borderBottom: '1px solid #ede9fe',
          padding: '0.875rem 2rem',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        {/* Logo */}
        <span style={{ fontSize: '1.2rem', fontWeight: 900, color: '#7209B7' }}>
          🔮 MindCare
        </span>

        {/* Auth buttons */}
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <Link
            to="/login"
            className="lp-nav-login"
            style={{
              padding: '0.5rem 1.25rem',
              color: '#7209B7',
              fontWeight: 700,
              fontSize: '0.875rem',
              textDecoration: 'none',
              borderRadius: 10,
              border: '1.5px solid #c4b5fd',
              transition: 'background 0.18s',
            }}
          >
            دخول
          </Link>
          <Link
            to="/register"
            style={{
              padding: '0.5rem 1.25rem',
              background: '#7209B7',
              color: 'white',
              fontWeight: 700,
              fontSize: '0.875rem',
              textDecoration: 'none',
              borderRadius: 10,
              boxShadow: '0 4px 14px rgba(114,9,183,0.35)',
              transition: 'opacity 0.18s',
            }}
          >
            تسجيل مجاني
          </Link>
        </div>
      </nav>

      {/* ══════════════════════════════════════════════════════════════
          HERO
      ══════════════════════════════════════════════════════════════ */}
      <header
        style={{
          position: 'relative',
          textAlign: 'center',
          padding: 'clamp(4.5rem, 10vw, 7.5rem) 1.5rem clamp(5.5rem, 13vw, 9rem)',
          background: 'linear-gradient(160deg, #10002B 0%, #1E0050 38%, #3A0078 72%, #7209B7 100%)',
          overflow: 'hidden',
        }}
      >
        {/* Animated breathing rings */}
        {[240, 400, 560, 720, 880].map((size, i) => (
          <div
            key={size}
            className="lp-ring"
            style={{
              width: size,
              height: size,
              top: '50%',
              left: '50%',
              animationDelay: `${i * 1.1}s`,
              opacity: 0.6 - i * 0.1,
            }}
          />
        ))}

        {/* Content */}
        <div className="lp-hero-content" style={{ position: 'relative', zIndex: 1, maxWidth: 680, margin: '0 auto' }}>

          {/* Top badge */}
          <div style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.4rem',
            background: 'rgba(199,125,255,0.14)',
            border: '1px solid rgba(199,125,255,0.3)',
            borderRadius: 999,
            padding: '0.35rem 1.2rem',
            color: '#C77DFF',
            fontSize: '0.82rem',
            fontWeight: 700,
            marginBottom: '1.75rem',
          }}>
            🎓 مشروع التخرج · جامعة EELU · 2026
          </div>

          {/* Headline */}
          <h1 style={{
            fontSize: 'clamp(2.2rem, 6vw, 4rem)',
            fontWeight: 900,
            color: 'white',
            lineHeight: 1.2,
            margin: '0 0 1.25rem',
          }}>
            اعتنِ بصحتك النفسية<br />
            <span style={{ color: '#C77DFF' }}>بذكاء حقيقي</span>
          </h1>

          {/* Sub-headline */}
          <p style={{
            fontSize: 'clamp(0.95rem, 2.5vw, 1.1rem)',
            color: 'rgba(255,255,255,0.68)',
            lineHeight: 1.95,
            margin: '0 auto 2.75rem',
            maxWidth: 520,
          }}>
            منصة متكاملة تجمع بين الذكاء الاصطناعي والدعم النفسي —
            لتتبع مشاعرك وتقييم حالتك والحصول على دعم مخصص.
          </p>

          {/* CTA buttons */}
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
            <Link
              to="/register"
              className="lp-btn-primary"
              style={{
                padding: '0.95rem 2.5rem',
                background: 'linear-gradient(135deg, #C77DFF, #F72585)',
                color: 'white',
                borderRadius: 14,
                fontWeight: 800,
                fontSize: '1rem',
                textDecoration: 'none',
                boxShadow: '0 0 32px rgba(247,37,133,0.38)',
                letterSpacing: '0.01em',
                transition: 'opacity 0.18s',
              }}
            >
              ابدأ رحلتك مجاناً →
            </Link>
            <Link
              to="/login"
              className="lp-btn-secondary"
              style={{
                padding: '0.95rem 2.5rem',
                background: 'rgba(255,255,255,0.1)',
                backdropFilter: 'blur(10px)',
                color: 'white',
                borderRadius: 14,
                fontWeight: 700,
                fontSize: '1rem',
                textDecoration: 'none',
                border: '1px solid rgba(255,255,255,0.22)',
                transition: 'background 0.18s',
              }}
            >
              لديّ حساب بالفعل
            </Link>
          </div>
        </div>
      </header>

      {/* ══════════════════════════════════════════════════════════════
          FEATURES
      ══════════════════════════════════════════════════════════════ */}
      <section style={{ maxWidth: 1060, margin: '0 auto', padding: 'clamp(3.5rem,9vw,5.5rem) 1.5rem' }}>

        {/* Section header */}
        <div style={{ textAlign: 'center', marginBottom: '3rem' }}>
          <span style={{
            display: 'inline-block',
            color: '#7209B7',
            fontWeight: 700,
            fontSize: '0.82rem',
            letterSpacing: '0.1em',
            textTransform: 'uppercase',
            marginBottom: '0.5rem',
          }}>
            المميزات
          </span>
          <h2 style={{
            fontSize: 'clamp(1.6rem, 4vw, 2.25rem)',
            fontWeight: 900,
            color: '#1a1a2e',
            margin: 0,
          }}>
            كل ما تحتاجه في مكان واحد
          </h2>
        </div>

        {/* Feature grid */}
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '1.25rem',
        }}>
          {FEATURES.map((f) => (
            <div
              key={f.title}
              className="lp-card"
              style={{
                background: 'white',
                borderRadius: 20,
                padding: '1.5rem',
                boxShadow: '0 2px 14px rgba(114,9,183,0.06)',
                border: '1px solid #f0e6ff',
              }}
            >
              {/* Icon box */}
              <div style={{
                width: 50,
                height: 50,
                borderRadius: 14,
                background: '#f5f0ff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '1.5rem',
                marginBottom: '1rem',
              }}>
                {f.icon}
              </div>

              <h3 style={{ fontSize: '0.95rem', fontWeight: 800, color: '#2d1b6b', margin: '0 0 0.5rem' }}>
                {f.title}
              </h3>
              <p style={{ fontSize: '0.82rem', color: '#6b7280', lineHeight: 1.8, margin: 0 }}>
                {f.desc}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════
          HOW IT WORKS
      ══════════════════════════════════════════════════════════════ */}
      <section style={{
        background: 'linear-gradient(135deg, #f5f0ff 0%, #faf7ff 100%)',
        padding: 'clamp(3.5rem,9vw,5.5rem) 1.5rem',
      }}>
        <div style={{ maxWidth: 760, margin: '0 auto', textAlign: 'center' }}>
          <span style={{
            display: 'inline-block',
            color: '#7209B7',
            fontWeight: 700,
            fontSize: '0.82rem',
            letterSpacing: '0.1em',
            textTransform: 'uppercase',
            marginBottom: '0.5rem',
          }}>
            كيف تبدأ
          </span>
          <h2 style={{
            fontSize: 'clamp(1.6rem, 4vw, 2.25rem)',
            fontWeight: 900,
            color: '#1a1a2e',
            margin: '0.4rem 0 3.5rem',
          }}>
            ثلاث خطوات فقط
          </h2>

          <div style={{ display: 'flex', gap: '2.5rem', flexWrap: 'wrap', justifyContent: 'center' }}>
            {STEPS.map((s) => (
              <div key={s.num} style={{ flex: '1 1 180px', maxWidth: 210 }}>
                {/* Circle */}
                <div style={{
                  width: 68,
                  height: 68,
                  borderRadius: '50%',
                  background: 'linear-gradient(135deg, #7209B7, #3A0078)',
                  color: 'white',
                  fontSize: '1.6rem',
                  fontWeight: 900,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  margin: '0 auto 1.25rem',
                  boxShadow: '0 10px 26px rgba(114,9,183,0.32)',
                }}>
                  {s.num}
                </div>
                <h3 style={{ fontWeight: 800, color: '#2d1b6b', fontSize: '0.95rem', margin: '0 0 0.5rem' }}>
                  {s.title}
                </h3>
                <p style={{ color: '#6b7280', fontSize: '0.82rem', lineHeight: 1.8, margin: 0 }}>
                  {s.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════
          TECH STACK
      ══════════════════════════════════════════════════════════════ */}
      <section style={{
        background: 'linear-gradient(150deg, #10002B 0%, #1E0050 50%, #3A0078 100%)',
        padding: 'clamp(3.5rem,9vw,5.5rem) 1.5rem',
        textAlign: 'center',
      }}>
        <span style={{
          display: 'inline-block',
          color: '#C77DFF',
          fontWeight: 700,
          fontSize: '0.82rem',
          letterSpacing: '0.1em',
          textTransform: 'uppercase',
          marginBottom: '0.5rem',
        }}>
          التقنيات المستخدمة
        </span>
        <h2 style={{
          color: 'white',
          fontSize: 'clamp(1.4rem, 3.5vw, 2rem)',
          fontWeight: 900,
          margin: '0.4rem 0 3rem',
        }}>
          مبني بأحدث التقنيات
        </h2>

        <div style={{
          display: 'flex',
          justifyContent: 'center',
          gap: '1.25rem',
          flexWrap: 'wrap',
          maxWidth: 820,
          margin: '0 auto',
        }}>
          {TECH_STACK.map((t) => (
            <div
              key={t.name}
              style={{
                background: 'rgba(255,255,255,0.08)',
                border: '1px solid rgba(199,125,255,0.22)',
                borderRadius: 18,
                padding: '1.25rem 1.75rem',
                backdropFilter: 'blur(12px)',
                minWidth: 130,
                textAlign: 'center',
              }}
            >
              <div style={{ fontSize: '1.8rem', marginBottom: '0.6rem', lineHeight: 1 }}>
                {t.icon}
              </div>
              <div style={{ color: 'white', fontWeight: 800, fontSize: '0.95rem' }}>
                {t.name}
              </div>
              <div style={{ color: '#C77DFF', fontSize: '0.75rem', marginTop: '0.3rem' }}>
                {t.role}
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════
          FINAL CTA
      ══════════════════════════════════════════════════════════════ */}
      <section style={{ padding: 'clamp(4rem,10vw,6.5rem) 1.5rem', textAlign: 'center' }}>
        <div style={{ maxWidth: 560, margin: '0 auto' }}>
          <div style={{ fontSize: '3.5rem', lineHeight: 1, marginBottom: '1.25rem' }}>🔮</div>
          <h2 style={{
            fontSize: 'clamp(1.6rem, 4vw, 2.25rem)',
            fontWeight: 900,
            color: '#2d1b6b',
            margin: '0 0 1rem',
          }}>
            جاهز تبدأ رحلتك؟
          </h2>
          <p style={{ color: '#6b7280', lineHeight: 1.9, margin: '0 auto 2rem', fontSize: '0.95rem' }}>
            انضم الآن وابدأ في فهم نفسك بعمق وتحسين صحتك النفسية تدريجياً.
          </p>
          <Link
            to="/register"
            style={{
              display: 'inline-block',
              padding: '1.05rem 3.25rem',
              background: 'linear-gradient(135deg, #7209B7, #3A0078)',
              color: 'white',
              borderRadius: 16,
              fontWeight: 800,
              fontSize: '1.05rem',
              textDecoration: 'none',
              boxShadow: '0 10px 30px rgba(114,9,183,0.35)',
              transition: 'opacity 0.18s',
            }}
          >
            ابدأ مجاناً الآن ←
          </Link>
        </div>
      </section>

      {/* ══════════════════════════════════════════════════════════════
          FOOTER
      ══════════════════════════════════════════════════════════════ */}
      <footer style={{
        borderTop: '1px solid #ede9fe',
        padding: '2rem 1.5rem',
        textAlign: 'center',
        color: '#9ca3af',
        fontSize: '0.82rem',
      }}>
        MindCare — Graduation Project 2026 · EELU · Sohag University
      </footer>

    </div>
  )
}
