import { WorkspaceShell } from "@/components/editor/WorkspaceShell";

export default async function WorkspaceResumePage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <WorkspaceShell resumeId={id} />;
}
