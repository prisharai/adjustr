/**
 * In-browser demo engine — used when no backend is reachable, so the
 * deployed static site is fully usable without any server.
 *
 * This is a faithful TypeScript port of the backend's stub pipeline
 * (`ml/detectors/stub.py` + `ml/assessment/builder.py`): the five bundled
 * sample photos are recognized by SHA-256 and return hand-verified findings;
 * any other image gets deterministic placeholder output. Reports are labeled
 * `mode: "demo"` / `detector_backend: "browser-demo"` so they can never be
 * mistaken for real inference.
 */
import type { Assessment, Finding, Report } from "@/services/api";

type Severity = "minor" | "moderate" | "major" | "severe";
const SEVERITIES: Severity[] = ["minor", "moderate", "major", "severe"];

interface DamageType {
  slug: string;
  description: string;
  peril: string;
  component: string;
  costRanges: Record<Severity, [number, number]>;
  nextSteps: string[];
}

// Mirror of backend ml/assessment/taxonomy.py (single source of truth there;
// keep in sync — guarded by backend tests on the curated demo images).
const DAMAGE_TYPES: DamageType[] = [
  {
    slug: "water_stain",
    description: "water stain, water damage, or discoloration on a ceiling or wall",
    peril: "water",
    component: "drywall_ceiling",
    costRanges: { minor: [150, 500], moderate: [500, 1500], major: [1500, 4000], severe: [4000, 10000] },
    nextSteps: [
      "Locate and stop the moisture source before cosmetic repair",
      "Check for hidden moisture with a meter; dry out affected cavity",
    ],
  },
  {
    slug: "mold_growth",
    description: "mold or mildew growth on a wall, ceiling, or surface",
    peril: "mold_environmental",
    component: "drywall_ceiling",
    costRanges: { minor: [100, 400], moderate: [500, 1500], major: [1500, 6000], severe: [6000, 20000] },
    nextSteps: [
      "Engage a certified mold remediation contractor for testing",
      "Address underlying humidity or leak before remediation",
    ],
  },
  {
    slug: "wall_crack",
    description: "crack in a wall, ceiling, or foundation",
    peril: "structural",
    component: "foundation_structure",
    costRanges: { minor: [100, 400], moderate: [400, 1200], major: [1200, 5000], severe: [5000, 25000] },
    nextSteps: [
      "Have a structural engineer evaluate cracks wider than 1/4 inch",
      "Monitor crack width over time before cosmetic patching",
    ],
  },
  {
    slug: "drywall_hole",
    description: "hole or puncture in drywall or a wall",
    peril: "wear_impact",
    component: "drywall_ceiling",
    costRanges: { minor: [75, 250], moderate: [250, 600], major: [600, 1500], severe: [1500, 4000] },
    nextSteps: ["Patch and refinish; verify no utilities behind the opening"],
  },
  {
    slug: "peeling_paint",
    description: "peeling, bubbling, or flaking paint on a wall or ceiling",
    peril: "water",
    component: "paint_finishes",
    costRanges: { minor: [100, 300], moderate: [300, 900], major: [900, 2500], severe: [2500, 6000] },
    nextSteps: ["Investigate moisture intrusion before repainting"],
  },
  {
    slug: "roof_shingle_damage",
    description: "missing, cracked, curled, or lifted roof shingles",
    peril: "wind_storm",
    component: "roofing",
    costRanges: { minor: [150, 600], moderate: [600, 2000], major: [2000, 8000], severe: [8000, 25000] },
    nextSteps: [
      "Tarp exposed decking to prevent interior water intrusion",
      "Obtain a licensed roofer's inspection of the full slope",
    ],
  },
  {
    slug: "hail_dents",
    description: "hail dents or impact marks on a roof, siding, gutters, or metal surface",
    peril: "hail",
    component: "roofing",
    costRanges: { minor: [200, 800], moderate: [800, 3000], major: [3000, 10000], severe: [10000, 30000] },
    nextSteps: [
      "Document hail size and storm date for the carrier",
      "Inspect soft metals (vents, gutters) to corroborate hail impact",
    ],
  },
  {
    slug: "broken_window",
    description: "broken, cracked, or shattered window glass",
    peril: "wind_storm",
    component: "windows_doors",
    costRanges: { minor: [150, 400], moderate: [400, 1000], major: [1000, 2500], severe: [2500, 6000] },
    nextSteps: ["Board up openings to secure the property"],
  },
  {
    slug: "siding_damage",
    description: "dented, cracked, warped, or missing siding on an exterior wall",
    peril: "wind_storm",
    component: "siding_exterior",
    costRanges: { minor: [200, 600], moderate: [600, 2000], major: [2000, 7000], severe: [7000, 20000] },
    nextSteps: ["Check sheathing and moisture barrier behind damaged panels"],
  },
  {
    slug: "fire_smoke_damage",
    description: "fire damage, charring, burn marks, or soot and smoke staining",
    peril: "fire_smoke",
    component: "drywall_ceiling",
    costRanges: { minor: [500, 2000], moderate: [2000, 8000], major: [8000, 30000], severe: [30000, 100000] },
    nextSteps: [
      "Do not occupy until structural and electrical systems are cleared",
      "Engage a fire restoration contractor for smoke/odor mitigation",
    ],
  },
  {
    slug: "structural_collapse",
    description: "collapsed, sagging, or leaning wall, roof, or structural framing",
    peril: "structural",
    component: "foundation_structure",
    costRanges: { minor: [2000, 6000], moderate: [6000, 20000], major: [20000, 60000], severe: [60000, 200000] },
    nextSteps: [
      "Restrict access; treat the area as unsafe until engineer review",
      "Emergency shoring may be required before any other repair",
    ],
  },
  {
    slug: "flooring_damage",
    description: "warped, buckled, stained, or water-damaged flooring",
    peril: "water",
    component: "flooring",
    costRanges: { minor: [200, 600], moderate: [600, 2500], major: [2500, 8000], severe: [8000, 20000] },
    nextSteps: ["Check subfloor moisture before replacing finish flooring"],
  },
  {
    slug: "fallen_debris",
    description: "fallen tree, large branch, or storm debris on or against a structure",
    peril: "wind_storm",
    component: "landscape_debris",
    costRanges: { minor: [300, 1000], moderate: [1000, 3000], major: [3000, 8000], severe: [8000, 20000] },
    nextSteps: ["Arrange safe debris removal before assessing impact damage beneath"],
  },
  {
    slug: "gutter_damage",
    description: "damaged, detached, dented, or sagging gutter or downspout",
    peril: "wind_storm",
    component: "gutters",
    costRanges: { minor: [100, 300], moderate: [300, 800], major: [800, 2000], severe: [2000, 5000] },
    nextSteps: ["Restore drainage promptly to protect the foundation"],
  },
];

const BY_SLUG = new Map(DAMAGE_TYPES.map((d) => [d.slug, d]));

// SHA-256 → curated detections for the bundled demo photos
// (mirror of backend ml/detectors/demo_manifest.json).
const CURATED: Record<string, { slug: string; confidence: number; box: number[] }[]> = {
  "33c0f7cb922369f28069555921d8a86b857ffa8ff777d2db211c54a5017a3116": [
    { slug: "water_stain", confidence: 0.94, box: [0.33, 0.13, 0.77, 0.55] },
  ],
  b54de930f43332793d6ab2487d4610bc43b749ffcd90fb1e051f1289e2a836f9: [
    { slug: "mold_growth", confidence: 0.92, box: [0.0, 0.0, 0.3, 0.68] },
  ],
  "8c3f158e8e5b82ad274fc09ae1a92466454a09bed19ea0eaeee9dcab947febd8": [
    { slug: "wall_crack", confidence: 0.9, box: [0.6, 0.07, 0.72, 0.95] },
  ],
  "85cd57d46263d3aba905a6e2f6ce5cc84602fe0f9b2be6f4fe2bd53f447b18c3": [
    { slug: "roof_shingle_damage", confidence: 0.95, box: [0.1, 0.2, 0.9, 0.85] },
  ],
  ec4f0bf578f305329d0daeddba8238708c0a8d7a1fb434f887e190bb5a15a7f0: [
    { slug: "broken_window", confidence: 0.91, box: [0.25, 0.17, 0.75, 0.6] },
    { slug: "peeling_paint", confidence: 0.88, box: [0.02, 0.05, 0.2, 0.55] },
  ],
};

interface RawDetection {
  slug: string;
  confidence: number;
  box: { x1: number; y1: number; x2: number; y2: number };
  areaFraction: number;
}

async function imageSize(file: File): Promise<{ width: number; height: number }> {
  try {
    const bitmap = await createImageBitmap(file);
    const size = { width: bitmap.width, height: bitmap.height };
    bitmap.close();
    return size;
  } catch {
    return { width: 1000, height: 1000 };
  }
}

async function detect(file: File): Promise<RawDetection[]> {
  const bytes = await file.arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  const hex = Array.from(digest, (b) => b.toString(16).padStart(2, "0")).join("");
  const { width, height } = await imageSize(file);

  const curated = CURATED[hex];
  if (curated) {
    return curated.map((d) => ({
      slug: d.slug,
      confidence: d.confidence,
      box: {
        x1: d.box[0] * width,
        y1: d.box[1] * height,
        x2: d.box[2] * width,
        y2: d.box[3] * height,
      },
      areaFraction: (d.box[2] - d.box[0]) * (d.box[3] - d.box[1]),
    }));
  }

  // Same deterministic placeholder algorithm as the backend stub.
  const detections: RawDetection[] = [];
  const count = 1 + (digest[0] % 3);
  for (let i = 0; i < count; i++) {
    const type = DAMAGE_TYPES[digest[i + 1] % DAMAGE_TYPES.length];
    const cx = digest[i + 2] / 255;
    const cy = digest[i + 3] / 255;
    const w = 0.15 + 0.2 * (digest[i + 4] / 255);
    const h = 0.15 + 0.2 * (digest[i + 5] / 255);
    const fx1 = Math.max(0, cx - w / 2);
    const fy1 = Math.max(0, cy - h / 2);
    const fx2 = Math.min(1, cx + w / 2);
    const fy2 = Math.min(1, cy + h / 2);
    detections.push({
      slug: type.slug,
      confidence: 0.5 + 0.45 * (digest[i + 6] / 255),
      box: { x1: fx1 * width, y1: fy1 * height, x2: fx2 * width, y2: fy2 * height },
      areaFraction: (fx2 - fx1) * (fy2 - fy1),
    });
  }
  return detections;
}

function scoreSeverity(areaFractions: number[], count: number): Severity {
  const peak = Math.max(0, ...areaFractions);
  let score = peak >= 0.3 ? 3 : peak >= 0.12 ? 2 : peak >= 0.04 ? 1 : 0;
  if (count >= 6) score += 1;
  return SEVERITIES[Math.min(score, SEVERITIES.length - 1)];
}

function buildReport(
  perImage: { filename: string; detections: RawDetection[] }[],
  requestedModel: string
): Report {
  const groups = new Map<string, { det: RawDetection; imageIndex: number; filename: string }[]>();
  perImage.forEach(({ filename, detections }, imageIndex) => {
    for (const det of detections) {
      if (!groups.has(det.slug)) groups.set(det.slug, []);
      groups.get(det.slug)!.push({ det, imageIndex, filename });
    }
  });

  const findings: Finding[] = [];
  for (const [slug, entries] of groups) {
    const type = BY_SLUG.get(slug)!;
    const severity = scoreSeverity(entries.map((e) => e.det.areaFraction), entries.length);
    const confidence =
      entries.reduce((sum, e) => sum + e.det.confidence, 0) / entries.length;
    const [low, high] = type.costRanges[severity];
    const factor = 1 + 0.35 * Math.max(0, entries.length - 1);
    findings.push({
      damage_type: slug,
      description: type.description,
      peril: type.peril,
      component: type.component,
      severity,
      confidence: Math.round(confidence * 1000) / 1000,
      occurrences: entries.length,
      estimated_cost_usd: { low: Math.floor(low * factor), high: Math.floor(high * factor) },
      next_steps: type.nextSteps,
      evidence: entries.map((e) => ({
        image_index: e.imageIndex,
        image_filename: e.filename,
        confidence: Math.round(e.det.confidence * 1000) / 1000,
        bounding_box: e.det.box,
        area_fraction: Math.round(e.det.areaFraction * 10000) / 10000,
      })),
    });
  }
  findings.sort(
    (a, b) =>
      SEVERITIES.indexOf(b.severity) - SEVERITIES.indexOf(a.severity) ||
      b.estimated_cost_usd.high - a.estimated_cost_usd.high
  );

  const nextSteps: string[] = [];
  for (const f of findings)
    for (const s of f.next_steps) if (!nextSteps.includes(s)) nextSteps.push(s);

  const overall = findings.length
    ? findings.reduce(
        (best, f) =>
          SEVERITIES.indexOf(f.severity) > SEVERITIES.indexOf(best) ? f.severity : best,
        "minor" as Severity
      )
    : null;

  return {
    meta: {
      detector_backend: "browser-demo",
      requested_model: requestedModel,
      mode: "demo",
    },
    summary: {
      overall_severity: overall ?? "none",
      total_estimated_cost_usd: {
        low: findings.reduce((s, f) => s + f.estimated_cost_usd.low, 0),
        high: findings.reduce((s, f) => s + f.estimated_cost_usd.high, 0),
      },
      perils_identified: Array.from(new Set(findings.map((f) => f.peril))).sort(),
      components_affected: Array.from(new Set(findings.map((f) => f.component))).sort(),
      images_analyzed: perImage.length,
      total_detections: findings.reduce((s, f) => s + f.occurrences, 0),
      average_confidence: findings.length
        ? Math.round(
            (findings.reduce((s, f) => s + f.confidence, 0) / findings.length) * 1000
          ) / 1000
        : 0,
    },
    findings,
    recommended_next_steps: nextSteps,
    disclaimer:
      "Automated preliminary assessment from photos. Cost figures are " +
      "national-average ranges per damage type and are not a substitute for " +
      "an on-site inspection or a carrier-approved estimate.",
  };
}

const STORE_PREFIX = "adjustr.local.";

export async function createLocalAssessment(
  files: File[],
  model: string
): Promise<{ id: string }> {
  const perImage = await Promise.all(
    files.map(async (file) => ({
      filename: file.name,
      detections: await detect(file),
    }))
  );
  const id = `local-${Date.now().toString(36)}`;
  const assessment: Assessment = {
    id: id as unknown as number, // local ids are strings; API ids are numbers
    status: "completed",
    created_at: new Date().toISOString(),
    completed_at: new Date().toISOString(),
    error: null,
    images: files.map((f, i) => ({ id: i, filename: f.name, file_size: f.size })),
    report: buildReport(perImage, model),
  };
  sessionStorage.setItem(STORE_PREFIX + id, JSON.stringify(assessment));
  return { id };
}

export function isLocalId(id: string | number): boolean {
  return typeof id === "string" && id.startsWith("local-");
}

export function getLocalAssessment(id: string): Assessment {
  const raw = sessionStorage.getItem(STORE_PREFIX + id);
  if (!raw) throw new Error("Assessment not found (browser session storage)");
  return JSON.parse(raw) as Assessment;
}
