const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface CostRange {
  low: number;
  high: number;
}

export interface Evidence {
  image_index: number;
  image_filename: string;
  confidence: number;
  bounding_box: { x1: number; y1: number; x2: number; y2: number };
  area_fraction: number;
}

export interface Finding {
  damage_type: string;
  description: string;
  peril: string;
  component: string;
  severity: "minor" | "moderate" | "major" | "severe";
  confidence: number;
  occurrences: number;
  estimated_cost_usd: CostRange;
  next_steps: string[];
  evidence: Evidence[];
}

export interface Report {
  meta?: { detector_backend: string };
  summary: {
    overall_severity: string;
    total_estimated_cost_usd: CostRange;
    perils_identified: string[];
    components_affected: string[];
    images_analyzed: number;
    total_detections: number;
    average_confidence: number;
  };
  findings: Finding[];
  recommended_next_steps: string[];
  disclaimer: string;
}

export interface Assessment {
  id: number;
  status: "pending" | "processing" | "completed" | "failed";
  created_at: string;
  completed_at: string | null;
  error: string | null;
  images: { id: number; filename: string; file_size: number }[];
  report: Report | null;
}

export async function createAssessment(files: File[]): Promise<{ id: number }> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  const res = await fetch(`${API_BASE}/api/assessments`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail ?? `Upload failed (${res.status})`);
  }
  return res.json();
}

export const DEMO_IMAGES = [
  "demo_water_ceiling.jpg",
  "demo_wall_crack.jpg",
  "demo_mold.jpg",
  "demo_roof_shingles.jpg",
  "demo_broken_window.jpg",
];

/** Load the bundled sample photos (served from /public/demo) as File objects. */
export async function loadDemoImages(): Promise<File[]> {
  return Promise.all(
    DEMO_IMAGES.map(async (name) => {
      const res = await fetch(`/demo/${name}`);
      if (!res.ok) throw new Error(`Missing demo image ${name}`);
      return new File([await res.blob()], name, { type: "image/jpeg" });
    })
  );
}

export async function getAssessment(id: string | number): Promise<Assessment> {
  const res = await fetch(`${API_BASE}/api/assessments/${id}`);
  if (!res.ok) throw new Error(`Assessment not found (${res.status})`);
  return res.json();
}
