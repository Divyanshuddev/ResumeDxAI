"""Structured resume, template, AI operation, upload, job matching, and billing schemas."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

# ---------------------------------------------------------------------------
# Structured Resume Data Model (Section 5)
# ---------------------------------------------------------------------------

TemplateId = Literal["modern", "corporate", "executive", "technical", "creative"]
SectionKey = Literal[
    "summary",
    "experience",
    "skills",
    "projects",
    "education",
    "certifications",
    "achievements",
    "languages",
]
AlignmentType = Literal["left", "center", "right"]
HeadingStyleType = Literal["bold", "uppercase", "underline", "accent-bar"]
BulletStyleType = Literal["disc", "dash", "square", "none"]


class PersonalInfo(BaseModel):
    fullName: str = Field(default="", max_length=120)
    jobTitle: str = Field(default="", max_length=120)
    email: str = Field(default="", max_length=160)
    phone: str = Field(default="", max_length=60)
    location: str = Field(default="", max_length=120)
    linkedin: str = Field(default="", max_length=240)
    portfolio: str = Field(default="", max_length=240)


class ExperienceItem(BaseModel):
    id: str = Field(..., max_length=64)
    company: str = Field(..., max_length=160)
    role: str = Field(..., max_length=160)
    location: str = Field(default="", max_length=120)
    startDate: str = Field(default="", max_length=60)
    endDate: str = Field(default="", max_length=60)
    current: bool = False
    bullets: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    id: str = Field(..., max_length=64)
    institution: str = Field(..., max_length=180)
    degree: str = Field(..., max_length=160)
    fieldOfStudy: str = Field(default="", max_length=160)
    startDate: str = Field(default="", max_length=60)
    endDate: str = Field(default="", max_length=60)
    gpa: str = Field(default="", max_length=32)
    highlights: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    id: str = Field(..., max_length=64)
    name: str = Field(..., max_length=160)
    role: str = Field(default="", max_length=120)
    url: str = Field(default="", max_length=240)
    technologies: list[str] = Field(default_factory=list)
    description: str = Field(default="", max_length=1200)
    bullets: list[str] = Field(default_factory=list)


class CertificationItem(BaseModel):
    id: str = Field(..., max_length=64)
    name: str = Field(..., max_length=180)
    issuer: str = Field(default="", max_length=160)
    date: str = Field(default="", max_length=60)
    credentialUrl: str = Field(default="", max_length=240)


class ResumeLayout(BaseModel):
    template: TemplateId = "modern"
    columns: Literal[1, 2] = 1
    fontFamily: str = Field(default="Inter", max_length=80)
    fontSize: float = Field(default=10.0, ge=8.0, le=14.0)
    headingSize: float = Field(default=14.0, ge=10.0, le=22.0)
    nameSize: float = Field(default=26.0, ge=16.0, le=42.0)
    alignment: AlignmentType = "left"
    primaryColor: str = Field(default="#2563EB", pattern=r"^#[0-9A-Fa-f]{6}$")
    margin: float = Field(default=18.0, ge=8.0, le=34.0)
    sectionSpacing: float = Field(default=12.0, ge=4.0, le=28.0)
    paragraphSpacing: float = Field(default=6.0, ge=2.0, le=18.0)
    lineSpacing: float = Field(default=1.3, ge=1.0, le=2.0)
    headingStyle: HeadingStyleType = "bold"
    bulletStyle: BulletStyleType = "disc"


class ResumeData(BaseModel):
    personalInfo: PersonalInfo = Field(default_factory=PersonalInfo)
    summary: str = Field(default="", max_length=2500)
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    layout: ResumeLayout = Field(default_factory=ResumeLayout)
    sectionOrder: list[SectionKey] = Field(
        default_factory=lambda: [
            "summary",
            "experience",
            "skills",
            "projects",
            "education",
            "certifications",
        ]
    )

    @field_validator("skills", "achievements", "languages")
    @classmethod
    def deduplicate_short_strings(cls, items: list[str]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for item in items:
            cleaned = item.strip()
            if cleaned and cleaned.lower() not in seen:
                seen.add(cleaned.lower())
                result.append(cleaned)
        return result


# ---------------------------------------------------------------------------
# Auth Schemas
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    start_free_trial: bool = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    full_name: str
    email: EmailStr
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserPublic
    access_token: str
    token_type: str = "bearer"


# ---------------------------------------------------------------------------
# Resume & Version Schemas
# ---------------------------------------------------------------------------


class ResumeCreate(BaseModel):
    title: str = Field(default="Untitled Resume", min_length=1, max_length=160)
    template_id: TemplateId = "modern"
    data: ResumeData | None = None


class ResumeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    template_id: TemplateId | None = None
    data: ResumeData | None = None
    layout_patch: dict[str, Any] | None = None
    section_patch: dict[str, Any] | None = None
    checkpoint_label: str | None = Field(default=None, max_length=120)
    change_summary: str | None = Field(default=None, max_length=400)


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    template_id: str
    data: ResumeData
    current_version_number: int
    last_saved_at: datetime
    created_at: datetime
    updated_at: datetime


class ResumeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    template_id: str
    current_version_number: int
    last_saved_at: datetime
    updated_at: datetime


class ResumeVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    resume_id: UUID
    version_number: int
    label: str | None
    change_summary: str
    snapshot: ResumeData
    created_by_ai: bool
    created_at: datetime


class CheckpointRequest(BaseModel):
    label: str = Field(..., min_length=1, max_length=120)
    change_summary: str = Field(default="Manual checkpoint saved", max_length=400)


# ---------------------------------------------------------------------------
# AI Chat & Structured Operation Schemas
# ---------------------------------------------------------------------------

OperationType = Literal[
    "update_personal_info",
    "update_summary",
    "add_experience",
    "update_experience",
    "delete_experience",
    "add_education",
    "update_education",
    "delete_education",
    "add_skills",
    "update_skills",
    "remove_skill",
    "add_project",
    "update_project",
    "delete_project",
    "add_certification",
    "add_achievement",
    "add_language",
    "reorder_sections",
    "remove_section",
    "restore_section",
    "update_layout",
    "fit_to_one_page",
    "no_op",
]


class StructuredAIOperation(BaseModel):
    operation: OperationType
    changes: dict[str, Any] = Field(default_factory=dict)
    explanation: str = Field(..., min_length=1, max_length=500)
    requires_confirmation: bool = False


class AIResponseEnvelope(BaseModel):
    assistant_message: str = Field(..., min_length=1, max_length=4000)
    operations: list[StructuredAIOperation] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    missing_info_questions: list[str] = Field(default_factory=list)
    ats_warnings: list[str] = Field(default_factory=list)
    provider: str = "deterministic"


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict, validation_alias="meta")
    created_at: datetime


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=6000)
    selected_section: SectionKey | None = None
    confirm_operation_ids: list[UUID] = Field(default_factory=list)
    confirm_destructive: bool = False
    stream: bool = False


class ChatTurnResponse(BaseModel):
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
    applied_operations: list[dict[str, Any]] = Field(default_factory=list)
    pending_confirmations: list[dict[str, Any]] = Field(default_factory=list)
    updated_resume: ResumeOut
    suggestions: list[str] = Field(default_factory=list)
    missing_info_questions: list[str] = Field(default_factory=list)
    ats_warnings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Upload & Job Matching Schemas
# ---------------------------------------------------------------------------


class ParsedResumeResponse(BaseModel):
    document_id: UUID
    filename: str
    extraction_method: str
    confidence: Literal["high", "medium", "low"]
    parsed_data: ResumeData
    raw_text_preview: str
    uncertain_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class JobMatchRequest(BaseModel):
    job_description: str = Field(..., min_length=30, max_length=20000)
    target_role: str | None = Field(default=None, max_length=160)
    apply_truthful_tailoring: bool = False


class JobMatchReport(BaseModel):
    target_role: str
    ats_compatibility_score: int = Field(..., ge=0, le=100)
    disclaimer: str
    required_skills: list[str]
    matched_skills: list[str]
    missing_skills: list[str]
    weakly_represented_skills: list[str]
    recommended_improvements: list[str]
    tailored_summary_suggestion: str | None = None
    tailored_applied: bool = False
    updated_resume: ResumeOut | None = None


# ---------------------------------------------------------------------------
# Subscription & Billing Schemas (Section 23)
# ---------------------------------------------------------------------------

SubscriptionStatus = Literal[
    "trialing",
    "active",
    "past_due",
    "cancelled",
    "expired",
    "payment_failed",
]


class TrialActivationRequest(BaseModel):
    consent_to_terms_and_renewal: bool = True
    preferred_payment_method: Literal["upi", "card", "manual_after_trial"] = "manual_after_trial"


class CheckoutSessionRequest(BaseModel):
    payment_method: Literal["upi", "card"] = "upi"
    mandate_consent: bool = False


class VerifyPaymentRequest(BaseModel):
    razorpay_payment_id: str = Field(..., min_length=3, max_length=120)
    razorpay_order_id: str | None = Field(default=None, max_length=120)
    razorpay_subscription_id: str | None = Field(default=None, max_length=120)
    razorpay_signature: str = Field(..., min_length=8, max_length=256)
    payment_method: str = Field(default="upi", max_length=40)


class PaymentTransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    provider: str
    provider_payment_id: str | None
    provider_order_id: str | None
    amount_paise: int
    currency: str
    status: str
    failure_reason: str | None
    payment_method: str | None
    paid_at: datetime | None
    created_at: datetime


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: SubscriptionStatus
    plan_name: str = "ResumeDxAI Pro"
    monthly_price_inr: int = 29
    monthly_price_paise: int
    currency: str
    trial_days: int = 3
    trial_start_date: datetime | None
    trial_end_date: datetime | None
    trial_remaining_seconds: int = 0
    subscription_start_date: datetime | None
    current_billing_period_start: datetime | None
    current_billing_period_end: datetime | None
    provider: str
    provider_subscription_id: str | None
    mandate_consent_given: bool
    last_successful_payment_at: datetime | None
    next_billing_date: datetime | None
    cancellation_date: datetime | None
    has_premium_access: bool
    requires_manual_checkout_on_expiry: bool
    disclosure_text: str
