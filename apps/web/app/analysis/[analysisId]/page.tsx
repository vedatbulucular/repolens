import { AnalysisScreen } from "@/components/analysis-screen";
import { SiteHeader } from "@/components/site-header";

export default async function AnalysisPage({
  params,
}: {
  params: Promise<{ analysisId: string }>;
}) {
  const { analysisId } = await params;
  return (
    <div className="min-h-screen bg-slate-950 text-white">
      <SiteHeader />
      <AnalysisScreen analysisId={analysisId} />
    </div>
  );
}
