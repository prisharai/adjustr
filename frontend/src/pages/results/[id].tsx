import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/router";
import Head from "next/head";
import Link from "next/link";
import { Assessment, Finding, MODEL_LABELS, getAssessment } from "@/services/api";

const SEVERITY_STYLE: Record<string, string> = {
  minor: "bg-green-100 text-green-800",
  moderate: "bg-yellow-100 text-yellow-800",
  major: "bg-orange-100 text-orange-800",
  severe: "bg-red-100 text-red-800",
};

const usd = (n: number) => `$${n.toLocaleString()}`;

function FindingCard({ finding }: { finding: Finding }) {
  return (
    <div className="rounded-lg border border-gray-200 p-4">
      <div className="flex items-center justify-between">
        <h3 className="font-medium capitalize">
          {finding.damage_type.replace(/_/g, " ")}
        </h3>
        <span
          className={`rounded-full px-2 py-0.5 text-xs font-medium ${SEVERITY_STYLE[finding.severity]}`}
        >
          {finding.severity}
        </span>
      </div>
      <p className="mt-1 text-sm text-gray-600">
        {finding.component.replace(/_/g, " ")} · peril:{" "}
        {finding.peril.replace(/_/g, " ")} · {finding.occurrences} occurrence
        {finding.occurrences === 1 ? "" : "s"} · confidence{" "}
        {(finding.confidence * 100).toFixed(0)}%
      </p>
      <p className="mt-2 text-sm">
        Estimated repair: {usd(finding.estimated_cost_usd.low)} –{" "}
        {usd(finding.estimated_cost_usd.high)}
      </p>
      <p className="mt-1 text-xs text-gray-500">
        Evidence: {finding.evidence.map((e) => e.image_filename).join(", ")}
      </p>
      <ul className="mt-2 list-disc pl-5 text-sm text-gray-700">
        {finding.next_steps.map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ul>
    </div>
  );
}

export default function ResultsPage() {
  const router = useRouter();
  const { id } = router.query;
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [etaSeconds, setEtaSeconds] = useState<number | null>(null);
  // when we first observed inference producing output, for the ETA estimate
  const progressStart = useRef<{ t: number; processed: number } | null>(null);

  useEffect(() => {
    if (typeof id !== "string") return;
    let cancelled = false;
    const poll = async () => {
      try {
        const data = await getAssessment(id);
        if (cancelled) return;
        setAssessment(data);
        const processed = data.processed_images ?? 0;
        if (data.status === "processing" && processed > 0) {
          if (!progressStart.current) {
            progressStart.current = { t: Date.now(), processed };
          }
          const base = progressStart.current;
          const done = processed - base.processed;
          if (done > 0) {
            const perImage = (Date.now() - base.t) / done;
            setEtaSeconds(
              Math.ceil(((data.images.length - processed) * perImage) / 1000)
            );
          } else if (processed > 0) {
            // first poll already had progress; assume steady default rate
            setEtaSeconds(data.images.length - processed || null);
          }
        }
        if (data.status === "pending" || data.status === "processing") {
          setTimeout(poll, 1000);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : "Failed to load");
      }
    };
    poll();
    return () => {
      cancelled = true;
    };
  }, [id]);

  const report = assessment?.report;

  return (
    <main className="mx-auto max-w-2xl px-4 py-12">
      <Head>
        <title>Assessment #{String(id ?? "")} — AdjustR</title>
      </Head>
      <div className="flex items-center justify-between print:hidden">
        <Link href="/upload" className="text-sm text-blue-600 hover:underline">
          ← New assessment
        </Link>
        {report && (
          <button
            onClick={() => window.print()}
            className="rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50"
          >
            Download PDF
          </button>
        )}
      </div>
      <h1 className="mt-2 text-3xl font-semibold">Assessment #{String(id ?? "")}</h1>

      {report?.meta && (
        <span
          className={`mt-3 inline-block rounded-full px-3 py-1 text-xs font-medium ${
            report.meta.mode === "demo"
              ? "bg-amber-100 text-amber-900"
              : "bg-emerald-100 text-emerald-900"
          }`}
        >
          {MODEL_LABELS[report.meta.requested_model] ?? report.meta.requested_model}
          {report.meta.mode === "demo"
            ? " — demo/stub mode"
            : report.meta.requested_model === "locate_anything"
              ? " — real GPU inference"
              : " — real inference"}
        </span>
      )}

      {report?.meta?.mode === "demo" && (
        <div className="mt-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-sm text-amber-900 print:hidden">
          <strong>Demo mode.</strong>{" "}
          {report.meta.detector_backend === "browser-demo"
            ? "No backend was reachable, so this analysis ran in the browser's demo engine: "
            : "No NVIDIA CUDA GPU was available, so the model did not actually run: "}
          the five bundled sample photos return verified findings, but any
          other image gets placeholder output — not real analysis. See the{" "}
          <Link href="/gpu-guide" className="font-medium text-blue-700 hover:underline">
            GPU setup guide
          </Link>{" "}
          to enable real inference.
        </div>
      )}

      {error && <p className="mt-6 text-red-600">{error}</p>}

      {!error && !report && assessment?.status !== "failed" && (
        <div className="mt-6">
          <p className="text-gray-600">
            {(assessment?.processed_images ?? 0) === 0
              ? "Loading model and starting analysis…"
              : `Analyzing image ${Math.min(
                  (assessment?.processed_images ?? 0) + 1,
                  assessment?.images.length ?? 1
                )} of ${assessment?.images.length}`}
            {etaSeconds !== null && etaSeconds > 0 && (
              <span className="text-gray-400"> · ~{etaSeconds}s remaining</span>
            )}
          </p>
          <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-gray-200">
            <div
              className="h-full rounded-full bg-blue-600 transition-all duration-700"
              style={{
                width: `${
                  assessment?.images.length
                    ? Math.max(
                        4,
                        (100 * (assessment.processed_images ?? 0)) /
                          assessment.images.length
                      )
                    : 4
                }%`,
              }}
            />
          </div>
        </div>
      )}

      {assessment?.status === "failed" && (
        <p className="mt-6 text-red-600">{assessment.error ?? "Analysis failed."}</p>
      )}

      {report && (
        <>
          <section className="mt-6 rounded-lg bg-gray-50 p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-600">Overall severity</span>
              <span
                className={`rounded-full px-3 py-1 text-sm font-medium capitalize ${
                  SEVERITY_STYLE[report.summary.overall_severity] ??
                  "bg-gray-100 text-gray-700"
                }`}
              >
                {report.summary.overall_severity}
              </span>
            </div>
            <p className="mt-3 text-2xl font-semibold">
              {usd(report.summary.total_estimated_cost_usd.low)} –{" "}
              {usd(report.summary.total_estimated_cost_usd.high)}
            </p>
            <p className="text-sm text-gray-600">
              estimated total repair cost · {report.summary.images_analyzed} images ·{" "}
              {report.summary.total_detections} detections
            </p>
          </section>

          {report.notes && report.notes.length > 0 && (
            <div className="mt-4 rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900">
              {report.notes.map((n) => (
                <p key={n} className="mt-1 first:mt-0">
                  {n}
                </p>
              ))}
            </div>
          )}

          <section className="mt-6 space-y-4">
            {report.findings.length === 0 && !report.notes && (
              <p className="text-gray-600">No damage detected in these images.</p>
            )}
            {report.findings.map((f) => (
              <FindingCard key={f.damage_type} finding={f} />
            ))}
          </section>

          {report.recommended_next_steps.length > 0 && (
            <section className="mt-8">
              <h2 className="font-medium">Recommended next steps</h2>
              <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-gray-700">
                {report.recommended_next_steps.map((s) => (
                  <li key={s}>{s}</li>
                ))}
              </ol>
            </section>
          )}

          <p className="mt-8 text-xs text-gray-400">{report.disclaimer}</p>
        </>
      )}
    </main>
  );
}
