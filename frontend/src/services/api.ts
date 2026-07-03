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

export type ModelId = "locate_anything" | "yolov5";

export interface ModelInfo {
  id: ModelId;
  name: string;
  available: boolean;
  mode_if_selected: "real" | "demo";
  requires: string | null;
}

export const MODEL_LABELS: Record<string, string> = {
  locate_anything: "NVIDIA Locate Anything 3B",
  yolov5: "YOLOv5",
};

const MODEL_KEY = "adjustr.model";

export function getSelectedModel(): ModelId | null {
  if (typeof window === "undefined") return null;
  const value = sessionStorage.getItem(MODEL_KEY);
  return value === "locate_anything" || value === "yolov5" ? value : null;
}

export function setSelectedModel(model: ModelId): void {
  sessionStorage.setItem(MODEL_KEY, model);
}

/** Model catalog. When no backend is reachable the app runs fully
 * in-browser (demo engine), so this never throws for network failures. */
export async function fetchModels(): Promise<{
  models: ModelInfo[];
  online: boolean;
}> {
  try {
    const res = await fetch(`${API_BASE}/api/models`);
    if (!res.ok) throw new Error(`Could not load models (${res.status})`);
    return { models: await res.json(), online: true };
  } catch {
    return {
      online: false,
      models: [
        {
          id: "locate_anything",
          name: "NVIDIA Locate Anything 3B",
          available: false,
          mode_if_selected: "demo",
          requires: "NVIDIA CUDA GPU (~7 GB VRAM)",
        },
        {
          id: "yolov5",
          name: "YOLOv5",
          available: false,
          mode_if_selected: "demo",
          requires: "a running backend",
        },
      ],
    };
  }
}

export interface Report {
  meta?: {
    detector_backend: string;
    requested_model: string;
    mode: "real" | "demo";
  };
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
  notes?: string[];
  disclaimer: string;
}

export interface Assessment {
  id: number | string; // numeric from the API; "local-…" from the browser engine
  status: "pending" | "processing" | "completed" | "failed";
  created_at: string;
  completed_at: string | null;
  error: string | null;
  processed_images?: number;
  images: { id: number; filename: string; file_size: number }[];
  report: Report | null;
}

export async function createAssessment(
  files: File[],
  model: ModelId
): Promise<{ id: number | string }> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  form.append("model", model);
  let res: Response;
  try {
    res = await fetch(`${API_BASE}/api/assessments`, { method: "POST", body: form });
  } catch {
    // No backend reachable: run the whole pipeline in the browser instead.
    const { createLocalAssessment } = await import("@/services/localEngine");
    return createLocalAssessment(files, model);
  }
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
  const { isLocalId, getLocalAssessment } = await import("@/services/localEngine");
  if (isLocalId(id)) return getLocalAssessment(String(id));
  const res = await fetch(`${API_BASE}/api/assessments/${id}`);
  if (!res.ok) throw new Error(`Assessment not found (${res.status})`);
  return res.json();
}
