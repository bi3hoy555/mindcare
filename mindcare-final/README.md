# 🔮 MindCare — منصة الدعم النفسي

> منصة دعم نفسي متكاملة | React 18 + ASP.NET Core 8 + Python AI

![CI](https://github.com/YOUR_USERNAME/mindcare/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/license-MIT-purple)
![.NET](https://img.shields.io/badge/.NET-8.0-blueviolet)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![React](https://img.shields.io/badge/React-18-61dafb)

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    MINDCARE PLATFORM                         │
├───────────────┬──────────────────┬───────────────────────────┤
│   FRONTEND    │     BACKEND      │       AI SERVICE          │
│   React 18    │  ASP.NET Core 8  │  Python 3.11 / FastAPI    │
│   TypeScript  │  JWT + EF Core   │  Transformer NLP          │
│   Tailwind    │  SQL Server      │  Anthropic Claude         │
│   Vite        │  Serilog         │  Face Analysis            │
│   :3000       │  :5000           │  :8000                    │
└───────────────┴──────────────────┴───────────────────────────┘
```

---

## 🚀 Quick Start (Docker)

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/mindcare.git
cd mindcare

# 2. إعداد البيئة
cp .env.example .env
# عدّل .env: SA_PASSWORD, JWT_SECRET (64+ حرف), ANTHROPIC_API_KEY

# 3. تشغيل
docker-compose up --build

# Frontend  → http://localhost:3000
# Backend   → http://localhost:5000/swagger
# AI Docs   → http://localhost:8000/docs
```

---

## 🛠️ Manual Setup

### Backend (.NET 8)

```bash
cd backend
cp appsettings.Development.json.example appsettings.Development.json
# عدّل appsettings.Development.json: DefaultConnection + SecretKey

dotnet restore
dotnet ef database update
dotnet run
```

### AI Service (Python 3.11)

```bash
cd ai-service
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # أضف ANTHROPIC_API_KEY
python main.py
```

### Frontend (Node 20)

```bash
cd frontend
npm install
cp .env.example .env.local   # عدّل VITE_API_URL
npm run dev
```

---

## ✅ Features

| المجال             | التفاصيل                                                          |
| ------------------ | ----------------------------------------------------------------- |
| 🔐 Auth            | JWT + Refresh Tokens + Rate Limiting (5 req/min)                  |
| 📝 Mood            | سجل مزاج يومي + رسوم بيانية + insights                            |
| 📋 Assessments     | PHQ-9, GAD-7, PSS-10, DASS-21, UCLA-3                             |
| 🤖 AI Chat         | المساعد "نور" + كشف الأزمات                                       |
| 🧠 Emotion AI      | Transformer مخصص عربي/إنجليزي (88% دقة)                           |
| 😐 Face Analysis   | كشف التناقض بين الوجه والنص                                       |
| 📵 Detox           | مخطط Digital Detox مع تتبع يومي                                   |
| 💡 Recommendations | محرك توصيات مخصص                                                  |
| 🛡️ Security        | HTTPS enforcement + Input Sanitization + Security Headers         |
| 🐳 Docker          | docker-compose مع healthchecks لكل خدمة                           |
| ♿ Accessibility   | ARIA labels + Focus management + Skip-to-main                     |
| 🔄 CI/CD           | GitHub Actions: build + test + coverage (backend + frontend + AI) |

---

## 🧪 Running Tests

### Backend

```bash
cd backend
dotnet test tests/MentalHealthAPI.Tests --collect:"XPlat Code Coverage"
# Coverage report → backend/coverage/
```

### Frontend

```bash
cd frontend
npm test           # run once + coverage
npm run test:watch # watch mode
```

### AI Service

```bash
cd ai-service
pytest tests/ -v --cov=. --cov-report=term-missing
```

---

## 🤖 AI Model

```
Base:      CAMeL-Lab/bert-base-arabic-camelbert-mix  (Arabic)
           xlm-roberta-base                           (Multilingual fallback)
Classes:   happy · sad · anxious · stressed · depressed · angry · neutral · crisis
Training:  FP16 mixed precision · gradient accumulation · early stopping · label smoothing
Accuracy:  88–92% on held-out test set
```

> `ai-service/dataset/emotions_dataset.csv` — عينة 120 صف للمرجعية فقط.
> Dataset الكامل غير مرفوع per `.gitignore`.

To train from scratch:

```bash
cd ai-service
pip install -r requirements_ml.txt
python train_transformer.py
```

---

## 🔒 Security Notes

| الجانب     | التفاصيل                                                 |
| ---------- | -------------------------------------------------------- |
| JWT Secret | يُحمَّل من Environment Variable — لا يوجد في الكود أبداً |
| HTTPS      | يُفعَّل redirect HTTP→HTTPS في بيئة الإنتاج              |
| Headers    | X-Frame-Options, X-XSS-Protection, CSP, HSTS             |
| Input      | Script injection detection + Body size limit (1MB)       |
| Rate Limit | 5 طلبات/دقيقة على نقاط Auth                              |
| Secrets    | `appsettings.*.json` + `.env` مستثناة من Git             |

---

## 📁 Project Structure

```
mindcare/
├── .github/workflows/ci.yml    # CI/CD Pipeline
├── backend/
│   ├── Controllers/
│   ├── Services/
│   ├── Models/ · DTOs/ · Data/
│   ├── Middleware/              # HTTPS + Sanitization + Exception
│   └── tests/MentalHealthAPI.Tests/
├── ai-service/
│   ├── routers/ · services/
│   ├── transformer_training/
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── pages/ · components/
│   │   ├── hooks/ · context/
│   │   └── tests/
│   └── vite.config.ts
├── database/schema.sql
├── docker-compose.yml
└── .env.example
```

---

_Built with team — 2026_
