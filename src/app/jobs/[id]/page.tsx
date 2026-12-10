import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getServerApi } from "@/shared/lib/server-api";
import { formatSalary } from "@/shared/utils/format";
import { JobDetail } from "@/features/jobs";

type Params = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { id } = await params;
  const job = await (await getServerApi()).jobs.get(id).catch(() => null);
  if (!job) return { title: "Job not found" };
  return {
    title: `${job.title} at ${job.company.name}`,
    description: `${job.title} · ${job.company.name} · ${formatSalary(job.salaryMin, job.salaryMax)}. ${job.description}`,
  };
}

export default async function JobDetailPage({ params }: Params) {
  const { id } = await params;
  const api = await getServerApi();
  const [job, related, user] = await Promise.all([
    api.jobs.get(id),
    api.jobs.related(id).catch(() => []),
    api.user.get(),
  ]);
  if (!job) notFound();
  return <JobDetail job={job} related={related} skills={user.skills} />;
}
