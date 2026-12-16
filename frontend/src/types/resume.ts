export type TemplateId = "modern" | "corporate" | "executive" | "technical" | "creative";

export type SectionKey =
  | "summary"
  | "experience"
  | "skills"
  | "projects"
  | "education"
  | "certifications"
  | "achievements"
  | "languages";

export interface PersonalInfo {
  fullName: string;
  jobTitle: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  portfolio: string;
}

export interface ExperienceItem {
  id: string;
  company: string;
  role: string;
  location: string;
  startDate: string;
  endDate: string;
  current: boolean;
  bullets: string[];
}

export interface EducationItem {
  id: string;
  institution: string;
  degree: string;
  fieldOfStudy: string;
  startDate: string;
  endDate: string;
  gpa: string;
  highlights: string[];
}

export interface ProjectItem {
  id: string;
  name: string;
  role: string;
  url: string;
  technologies: string[];
  description: string;
  bullets: string[];
}

export interface CertificationItem {
  id: string;
  name: string;
  issuer: string;
  date: string;
  credentialUrl: string;
}

export interface ResumeLayout {
  template: TemplateId;
  columns: 1 | 2;
  fontFamily: string;
  fontSize: number;
  headingSize: number;
  nameSize: number;
  alignment: "left" | "center" | "right";
  primaryColor: string;
  margin: number;
  sectionSpacing: number;
  paragraphSpacing: number;
  lineSpacing: number;
  headingStyle: "bold" | "uppercase" | "underline" | "accent-bar";
  bulletStyle: "disc" | "dash" | "square" | "none";
}

export interface ResumeData {
  personalInfo: PersonalInfo;
  summary: string;
  experience: ExperienceItem[];
  education: EducationItem[];
  skills: string[];
  projects: ProjectItem[];
  certifications: CertificationItem[];
  achievements: string[];
  languages: string[];
  layout: ResumeLayout;
  sectionOrder: SectionKey[];
}

export interface ResumeOut {
  id: string;
  user_id: string;
  title: string;
  template_id: TemplateId;
  data: ResumeData;
  current_version_number: number;
  last_saved_at: string;
  created_at: string;
  updated_at: string;
}

export interface ResumeListItem {
  id: string;
  title: string;
  template_id: TemplateId;
  current_version_number: number;
  last_saved_at: string;
  updated_at: string;
}

export interface ResumeVersionOut {
  id: string;
  resume_id: string;
  version_number: number;
  label: string | null;
  change_summary: string;
  snapshot: ResumeData;
  created_by_ai: boolean;
  created_at: string;
}

export interface AppliedOperation {
  id: string;
  operation: string;
  changes: Record<string, unknown>;
  explanation: string;
  version_before: number;
  version_after: number;
}

export interface PendingConfirmation {
  operation: string;
  changes: Record<string, unknown>;
  explanation: string;
  confirmation_prompt: string;
}

export interface ChatMessageOut {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  metadata: {
    provider?: string;
    suggestions?: string[];
    missing_info_questions?: string[];
    ats_warnings?: string[];
    pending_confirmations?: PendingConfirmation[];
    applied_operations?: AppliedOperation[];
  };
  created_at: string;
}

export interface ChatTurnResponse {
  user_message: ChatMessageOut;
  assistant_message: ChatMessageOut;
  applied_operations: AppliedOperation[];
  pending_confirmations: PendingConfirmation[];
  updated_resume: ResumeOut;
  suggestions: string[];
  missing_info_questions: string[];
  ats_warnings: string[];
}

export interface ParsedResumeResponse {
  document_id: string;
  filename: string;
  extraction_method: string;
  confidence: "high" | "medium" | "low";
  parsed_data: ResumeData;
  raw_text_preview: string;
  uncertain_fields: string[];
  warnings: string[];
}

export interface JobMatchReport {
  target_role: string;
  ats_compatibility_score: number;
  disclaimer: string;
  required_skills: string[];
  matched_skills: string[];
  missing_skills: string[];
  weakly_represented_skills: string[];
  recommended_improvements: string[];
  tailored_summary_suggestion: string | null;
  tailored_applied: boolean;
  updated_resume: ResumeOut | null;
}

export interface TemplateCatalogItem {
  id: TemplateId;
  name: string;
  description: string;
  default_layout: ResumeLayout;
  preview_config: { accent: string; badge: string; atsSafe: boolean };
  is_premium: boolean;
  sort_order: number;
}

export type SubscriptionStatus =
  | "trialing"
  | "active"
  | "past_due"
  | "cancelled"
  | "expired"
  | "payment_failed";

export interface SubscriptionOut {
  id: string;
  user_id: string;
  status: SubscriptionStatus;
  plan_name: string;
  monthly_price_inr: number;
  monthly_price_paise: number;
  currency: string;
  trial_days: number;
  trial_start_date: string | null;
  trial_end_date: string | null;
  trial_remaining_seconds: number;
  subscription_start_date: string | null;
  current_billing_period_start: string | null;
  current_billing_period_end: string | null;
  provider: string;
  provider_subscription_id: string | null;
  mandate_consent_given: boolean;
  last_successful_payment_at: string | null;
  next_billing_date: string | null;
  cancellation_date: string | null;
  has_premium_access: boolean;
  requires_manual_checkout_on_expiry: boolean;
  disclosure_text: string;
}

export interface PaymentTransactionOut {
  id: string;
  provider: string;
  provider_payment_id: string | null;
  provider_order_id: string | null;
  amount_paise: number;
  currency: string;
  status: string;
  failure_reason: string | null;
  payment_method: string | null;
  paid_at: string | null;
  created_at: string;
}

export interface UserPublic {
  id: string;
  full_name: string;
  email: string;
  is_active: boolean;
  created_at: string;
}
