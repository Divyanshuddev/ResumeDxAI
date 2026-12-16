import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { ResumeDocumentRenderer } from "@/components/templates/ResumeDocumentRenderer";
import type { ResumeData, TemplateId } from "@/types/resume";

const sampleResume: ResumeData = {
  personalInfo: {
    fullName: "Alex Johnson",
    jobTitle: "Python AI Engineer",
    email: "alex@example.com",
    phone: "+91 9876543210",
    location: "Bengaluru, IN",
    linkedin: "https://linkedin.com/in/alex",
    portfolio: "https://alex.dev",
  },
  summary: "AI engineer building FastAPI and Next.js products.",
  experience: [
    {
      id: "exp1",
      company: "Acme AI",
      role: "Senior Backend Engineer",
      location: "Remote",
      startDate: "2023",
      endDate: "Present",
      current: true,
      bullets: ["Architected FastAPI services with PostgreSQL JSONB."],
    },
  ],
  education: [
    {
      id: "edu1",
      institution: "IIT Delhi",
      degree: "B.Tech",
      fieldOfStudy: "Computer Science",
      startDate: "2018",
      endDate: "2022",
      gpa: "8.9",
      highlights: [],
    },
  ],
  skills: ["Python", "FastAPI", "PostgreSQL", "Next.js"],
  projects: [
    {
      id: "proj1",
      name: "ResumeDxAI",
      role: "Lead Architect",
      url: "https://resumedx.ai",
      technologies: ["FastAPI", "Next.js"],
      description: "Conversational AI resume designer.",
      bullets: ["Built real-time structured JSON editing pipeline."],
    },
  ],
  certifications: [{ id: "c1", name: "AWS Certified Developer", issuer: "AWS", date: "2024", credentialUrl: "" }],
  achievements: ["Winner, National AI Hackathon 2024"],
  languages: ["English", "Hindi"],
  layout: {
    template: "modern",
    columns: 1,
    fontFamily: "Inter",
    fontSize: 10,
    headingSize: 13,
    nameSize: 26,
    alignment: "left",
    primaryColor: "#2563EB",
    margin: 18,
    sectionSpacing: 12,
    paragraphSpacing: 6,
    lineSpacing: 1.35,
    headingStyle: "accent-bar",
    bulletStyle: "disc",
  },
  sectionOrder: [
    "summary",
    "experience",
    "skills",
    "projects",
    "education",
    "certifications",
    "achievements",
    "languages",
  ],
};

describe("ResumeDocumentRenderer", () => {
  const templates: TemplateId[] = ["modern", "corporate", "executive", "technical", "creative"];

  it.each(templates)("renders all structured content cleanly in %s template", (tpl) => {
    const data: ResumeData = {
      ...sampleResume,
      layout: { ...sampleResume.layout, template: tpl, columns: tpl === "creative" ? 2 : 1 },
    };
    render(<ResumeDocumentRenderer data={data} selectedSection={null} />);

    expect(screen.getByText("Alex Johnson")).toBeInTheDocument();
    expect(screen.getByText("Senior Backend Engineer")).toBeInTheDocument();
    expect(screen.getByText(/ResumeDxAI/)).toBeInTheDocument();
    expect(screen.getByText(/IIT Delhi/)).toBeInTheDocument();
  });

  it("invokes onSelectSection when a section block is clicked", () => {
    const onSelect = vi.fn();
    render(
      <ResumeDocumentRenderer
        data={sampleResume}
        selectedSection="projects"
        onSelectSection={onSelect}
      />
    );
    fireEvent.click(screen.getByText(/ResumeDxAI/));
    expect(onSelect).toHaveBeenCalledWith("projects");
  });
});
