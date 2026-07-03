# AdjustR

AI property damage assessment. Upload a batch of property photos and get a
structured, adjuster-style damage report: findings by peril and building
component, four-level severity, image-level evidence, repair-cost ranges, and
recommended next steps.

**Backend-focused project.** The interesting parts are the inference pipeline,
the assessment engine, and the benchmark; the frontend is intentionally a
minimal two-page client.

## How it works

```
POST /api/assessments (multipart, 1-15 images)
        │  validate + persist images, 202 Accepted
        ▼
background pipeline
        │  NVIDIA LocateAnything-3B — open-vocabulary grounding:
        │  each damage type in the taxonomy is a natural-language query
        │  ("missing, cracked, curled, or lifted roof shingles", ...)
        ▼
assessment engine (ml/assessment)
        │  merge detections across images into findings, score severity
        │  from extent + frequency, attach cost ranges and next steps
        ▼
GET /api/assessments/{id} → structured JSON report
```

### Why LocateAnything instead of YOLO

The previous version ran a COCO-pretrained YOLOv8 and heuristically mapped
generic object classes onto damage types — it could not actually represent
damage concepts. [LocateAnything-3B](https://huggingface.co/nvidia/LocateAnything-3B)
is a vision-language grounding model: it localizes anything you can describe
in natural language, so the damage taxonomy *is* the query set.
`backend/benchmarks/` contains a reproducible pipeline (mAP@0.5, recall,
latency, per-class charts) quantifying the difference on public
damage-detection datasets — see [benchmarks/README.md](backend/benchmarks/README.md).

### Architecture

```
backend/
  app/                  FastAPI application
    routers/            HTTP endpoints
    services/           storage (validated uploads), pipeline (background inference)
    models.py           SQLAlchemy 2.0 ORM (Assessment, PropertyImage)
    config.py           typed settings (pydantic-settings)
  ml/
    detectors/          Detector interface + LocateAnything / YOLOv8 / stub backends
    assessment/         damage taxonomy, severity scoring, report builder
  benchmarks/           dataset-agnostic COCO eval + charts
  tests/                pytest suite (runs against the stub backend, no GPU)
```

Key decisions:
- **Pluggable detectors** (`DETECTOR_BACKEND=locate_anything|yolov8|stub`):
  the deterministic stub lets the full pipeline run in CI and on GPU-less
  machines; LocateAnything needs an NVIDIA GPU (~7 GB VRAM, bfloat16).
- **SQLite by default, Postgres via `DATABASE_URL`** — zero-setup local runs.
- **Taxonomy as single source of truth** (`ml/assessment/taxonomy.py`): each
  damage type carries its grounding query, peril, affected component,
  severity-dependent cost ranges, and next steps.

## Quick start

```bash
# Backend (Python 3.11+)
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install && npm run dev                             # http://localhost:3000
```

Or with Docker: `docker compose up --build` (stub detector by default;
`DETECTOR_BACKEND=locate_anything docker compose up` on a CUDA host).

API docs at http://localhost:8000/docs.

**No backend required for the demo:** if the API is unreachable, the frontend
automatically runs an in-browser demo engine (a TypeScript port of the stub
pipeline in `frontend/src/services/localEngine.ts`) — so the static frontend
alone, deployed to Vercel/Netlify, is a fully working product demo. Reports
produced this way are labeled *demo mode*; a running backend enables real
YOLOv5 inference anywhere and Locate Anything on CUDA hosts.

The app opens on a **model picker**: NVIDIA Locate Anything 3B (requires a
CUDA GPU — falls back to a clearly-labeled demo mode without one; see
[docs/GPU_SETUP.md](docs/GPU_SETUP.md)) or YOLOv5 (real inference on any
machine). A *Try it with 5 sample damage photos* button runs a curated demo
that produces verified findings on any hardware.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

## Example report (excerpt)

```json
{
  "summary": {
    "overall_severity": "major",
    "total_estimated_cost_usd": { "low": 2700, "high": 9600 },
    "perils_identified": ["water", "wind_storm"],
    "components_affected": ["drywall_ceiling", "roofing"],
    "images_analyzed": 10
  },
  "findings": [
    {
      "damage_type": "roof_shingle_damage",
      "severity": "major",
      "occurrences": 4,
      "estimated_cost_usd": { "low": 2000, "high": 8000 },
      "evidence": [{ "image_filename": "roof_2.jpg", "bounding_box": { "x1": 120, "y1": 88, "x2": 640, "y2": 410 }, "confidence": 0.8 }],
      "next_steps": ["Tarp exposed decking to prevent interior water intrusion"]
    }
  ]
}
```

## License note

LocateAnything-3B is released under an NVIDIA non-commercial license; this
project uses it for research/portfolio purposes.
