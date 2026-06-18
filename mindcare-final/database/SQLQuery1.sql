-- ═══════════════════════════════════════════════════════
--  Mental Health Platform — SQL Server Schema (UPDATED)
-- ═══════════════════════════════════════════════════════

USE master;
GO

-- مسح الداتابيز القديمة لو موجودة لإنشائها من جديد بدون أخطاء
IF EXISTS (SELECT name FROM sys.databases WHERE name = 'MentalHealthDB')
BEGIN
    ALTER DATABASE MentalHealthDB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE MentalHealthDB;
END
GO

CREATE DATABASE MentalHealthDB;
GO

USE MentalHealthDB;
GO

-- ══════════════════════════════════
--  1. USERS (تمت إضافة العمود الناقص هنا)
-- ══════════════════════════════════
CREATE TABLE Users (
    Id                 INT IDENTITY(1,1) PRIMARY KEY,
    FullName           NVARCHAR(100)  NOT NULL,
    Email              NVARCHAR(200)  NOT NULL UNIQUE,
    PasswordHash       NVARCHAR(500)  NOT NULL,
    DateOfBirth        DATE           NULL,
    Gender             NVARCHAR(20)   NULL,       -- Male / Female / Other
    CreatedAt          DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    UpdatedAt          DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    IsActive           BIT            NOT NULL DEFAULT 1,
    AvatarUrl          NVARCHAR(500)  NULL,
    RefreshToken       NVARCHAR(500)  NULL,
    RefreshTokenExpiry DATETIME2      NULL,
    AnthropicApiKey    NVARCHAR(MAX)  NULL        -- << العمود الذي كان يسبب المشكلة تم إضافته هنا
);

-- ══════════════════════════════════
--  2. MOOD LOGS
-- ══════════════════════════════════
CREATE TABLE MoodLogs (
    Id          INT IDENTITY(1,1) PRIMARY KEY,
    UserId      INT            NOT NULL REFERENCES Users(Id) ON DELETE CASCADE,
    MoodType    NVARCHAR(30)   NOT NULL,  -- happy / sad / anxious / stressed / neutral
    MoodScore   TINYINT        NOT NULL,  -- 1-10
    Notes       NVARCHAR(1000) NULL,
    Tags        NVARCHAR(500)  NULL,      -- comma-separated e.g. "work,sleep"
    LoggedAt    DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    CreatedAt   DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

-- ══════════════════════════════════
--  3. ASSESSMENT TYPES
-- ══════════════════════════════════
CREATE TABLE AssessmentTypes (
    Id          INT IDENTITY(1,1) PRIMARY KEY,
    Code        NVARCHAR(20)   NOT NULL UNIQUE,  -- PHQ9, GAD7, PSS10, DASS21, UCLA3
    Name        NVARCHAR(100)  NOT NULL,
    Description NVARCHAR(500)  NULL,
    TotalItems  INT            NOT NULL,
    MaxScore    INT            NOT NULL,
    IsActive    BIT            NOT NULL DEFAULT 1
);

-- ══════════════════════════════════
--  4. ASSESSMENT RESULTS
-- ══════════════════════════════════
CREATE TABLE AssessmentResults (
    Id               INT IDENTITY(1,1) PRIMARY KEY,
    UserId           INT            NOT NULL REFERENCES Users(Id) ON DELETE CASCADE,
    AssessmentTypeId INT            NOT NULL REFERENCES AssessmentTypes(Id),
    TotalScore       INT            NOT NULL,
    SeverityLevel    NVARCHAR(30)   NOT NULL,  -- minimal / mild / moderate / severe
    Answers          NVARCHAR(MAX)  NOT NULL,  -- JSON: [{questionIndex, answer}]
    SubScores        NVARCHAR(MAX)  NULL,       -- JSON: for DASS21 sub-scores
    TakenAt          DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

-- ══════════════════════════════════
--  6. CHAT SESSIONS
-- ══════════════════════════════════
CREATE TABLE ChatSessions (
    Id          INT IDENTITY(1,1) PRIMARY KEY,
    UserId      INT            NOT NULL REFERENCES Users(Id) ON DELETE CASCADE,
    Title       NVARCHAR(200)  NULL,
    StartedAt   DATETIME2      NOT NULL DEFAULT GETUTCDATE(),
    EndedAt     DATETIME2      NULL,
    IsActive    BIT            NOT NULL DEFAULT 1
);

-- ══════════════════════════════════
--  7. CHAT MESSAGES
-- ══════════════════════════════════
CREATE TABLE ChatMessages (
    Id              INT IDENTITY(1,1) PRIMARY KEY,
    SessionId       INT            NOT NULL REFERENCES ChatSessions(Id) ON DELETE CASCADE,
    Role            NVARCHAR(20)   NOT NULL,  -- user / assistant
    Content         NVARCHAR(MAX)  NOT NULL,
    EmotionDetected NVARCHAR(50)   NULL,      -- from AI service
    ConfidenceScore FLOAT          NULL,
    IsCrisis        BIT            NOT NULL DEFAULT 0,
    SentAt          DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

-- ══════════════════════════════════
--  8. EMOTION ANALYSES
-- ══════════════════════════════════
CREATE TABLE EmotionAnalyses (
    Id              INT IDENTITY(1,1) PRIMARY KEY,
    UserId          INT            NOT NULL REFERENCES Users(Id) ON DELETE CASCADE,
    InputText       NVARCHAR(2000) NOT NULL,
    DominantEmotion NVARCHAR(50)   NOT NULL,
    ConfidenceScore FLOAT          NOT NULL,
    AllScores       NVARCHAR(MAX)  NOT NULL,  -- JSON: {happy:0.8, sad:0.1, ...}
    Sentiment       NVARCHAR(20)   NOT NULL,  -- positive / negative / neutral
    SentimentScore  FLOAT          NOT NULL,  -- -1 to +1
    AnalyzedAt      DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

-- ══════════════════════════════════
--  9. RECOMMENDATIONS
-- ══════════════════════════════════
CREATE TABLE Recommendations (
    Id          INT IDENTITY(1,1) PRIMARY KEY,
    UserId      INT            NOT NULL REFERENCES Users(Id) ON DELETE CASCADE,
    Category    NVARCHAR(50)   NOT NULL,  -- exercise / tip / activity / book / movie
    Title       NVARCHAR(200)  NOT NULL,
    Description NVARCHAR(1000) NULL,
    ResourceUrl NVARCHAR(500)  NULL,
    BasedOn     NVARCHAR(100)  NULL,      -- mood / chat / assessment
    IsRead      BIT            NOT NULL DEFAULT 0,
    CreatedAt   DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

-- ══════════════════════════════════
--  10. DIGITAL DETOX PLANS
-- ══════════════════════════════════
CREATE TABLE DetoxPlans (
    Id              INT IDENTITY(1,1) PRIMARY KEY,
    UserId          INT            NOT NULL REFERENCES Users(Id) ON DELETE CASCADE,
    DailyScreenGoal INT            NOT NULL,  -- minutes
    BreakInterval   INT            NOT NULL,  -- minutes between breaks
    StartDate       DATE           NOT NULL,
    EndDate         DATE           NULL,
    IsActive        BIT            NOT NULL DEFAULT 1,
    CreatedAt       DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

CREATE TABLE DetoxLogs (
    Id              INT IDENTITY(1,1) PRIMARY KEY,
    PlanId          INT            NOT NULL REFERENCES DetoxPlans(Id) ON DELETE CASCADE,
    UserId          INT            NOT NULL REFERENCES Users(Id),
    LogDate         DATE           NOT NULL,
    ScreenMinutes   INT            NOT NULL DEFAULT 0,
    BreaksTaken     INT            NOT NULL DEFAULT 0,
    OfflineActivity NVARCHAR(200)  NULL,
    Notes           NVARCHAR(500)  NULL,
    CreatedAt       DATETIME2      NOT NULL DEFAULT GETUTCDATE()
);

-- ══════════════════════════════════
--  INDEXES
-- ══════════════════════════════════
CREATE INDEX IX_MoodLogs_UserId_LoggedAt   ON MoodLogs(UserId, LoggedAt DESC);
CREATE INDEX IX_AssessmentResults_UserId   ON AssessmentResults(UserId, TakenAt DESC);
CREATE INDEX IX_ChatMessages_SessionId     ON ChatMessages(SessionId, SentAt);
CREATE INDEX IX_ChatSessions_UserId        ON ChatSessions(UserId, StartedAt DESC);
CREATE INDEX IX_EmotionAnalyses_UserId     ON EmotionAnalyses(UserId, AnalyzedAt DESC);
CREATE INDEX IX_Recommendations_UserId     ON Recommendations(UserId, CreatedAt DESC);
CREATE INDEX IX_DetoxLogs_PlanId_LogDate   ON DetoxLogs(PlanId, LogDate DESC);

-- ══════════════════════════════════
--  SEED DATA
-- ══════════════════════════════════
INSERT INTO AssessmentTypes (Code, Name, Description, TotalItems, MaxScore) VALUES
('PHQ9',  'PHQ-9 — مقياس الاكتئاب', 'يقيس أعراض الاكتئاب خلال الأسبوعين الماضيين', 9, 27),
('GAD7',  'GAD-7 — مقياس القلق العام', 'يقيس أعراض القلق العام خلال الأسبوعين الماضيين', 7, 21),
('PSS10', 'PSS-10 — مقياس الضغط المُدرَك', 'يقيس مستوى الضغط النفسي المدرك خلال الشهر الماضي', 10, 40),
('DASS21','DASS-21 — الاكتئاب والقلق والضغط', 'يقيس ثلاثة محاور: الاكتئاب والقلق والضغط', 21, 42),
('UCLA3', 'UCLA-3 — مقياس الوحدة', 'نسخة مختصرة من مقياس الوحدة للكشف عن الشعور بالعزلة', 3, 9);
GO