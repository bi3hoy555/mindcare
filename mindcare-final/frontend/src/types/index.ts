// src/types/index.ts
export interface User {
  id: number; fullName: string; email: string
  gender?: string; avatarUrl?: string; createdAt: string
}
export interface AuthResponse {
  userId: number; fullName: string; email: string
  accessToken: string; refreshToken: string; expiresAt: string
}
export interface MoodLog {
  id: number; moodType: string; moodScore: number
  notes?: string; tags?: string; loggedAt: string
}
export interface MoodInsight {
  averageScore: number; dominantMood: string; totalLogs: number
  moodDistribution: Record<string, number>; recentLogs: MoodLog[]
}
export interface AssessmentResult {
  id: number; assessmentCode: string; assessmentName: string
  totalScore: number; maxScore: number; severityLevel: string
  interpretation: string; subScores?: Record<string,number>; takenAt: string
}
export interface ChatMessage {
  id: number; role: 'user'|'assistant'; content: string
  emotionDetected?: string; confidenceScore?: number
  isCrisis: boolean; sentAt: string
}
export interface ChatSession {
  id: number; title?: string; isActive: boolean
  startedAt: string; messages: ChatMessage[]
}
export interface EmotionResult {
  emotion: string; confidence: number
  stressScore: number; crisisProbability: number
  depressionScore: number; sentiment: string
  sentimentScore: number; allScores?: Record<string,number>
  crisisFlag: boolean; languageDetected: string
  modelVersion: string; inferenceMs: number
}
export interface Recommendation {
  id: number; category: string; title: string
  description?: string; resourceUrl?: string
  isRead: boolean; createdAt: string
}
export interface DetoxSummary {
  dailyGoal: number; averageScreenTime: number
  goalAchievedDays: number; totalDaysTracked: number
  recentLogs: DetoxLog[]
}
export interface DetoxLog {
  logDate: string; screenMinutes: number
  breaksTaken: number; goalMet: boolean; offlineActivity?: string
}
export interface DashboardData {
  user: User; moodInsight: MoodInsight
  recentAssessments: AssessmentResult[]
  recommendations: Recommendation[]
  detoxSummary?: DetoxSummary
}
