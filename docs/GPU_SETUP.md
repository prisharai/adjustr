# Enabling real Locate Anything inference (GPU setup guide)

NVIDIA [LocateAnything-3B](https://huggingface.co/nvidia/LocateAnything-3B) is
a 3-billion-parameter vision-language model. It runs in bfloat16 and needs an
**NVIDIA CUDA GPU with ~7 GB of VRAM or more** (T4, RTX 3060+, A10, L4, ...).
It cannot run on Macs or CPU-only machines — on those, AdjustR automatically
falls back to a clearly-labeled demo mode.

## Option A — your own NVIDIA GPU (Linux/Windows)

1. Install an NVIDIA driver (≥ 535) and verify with `nvidia-smi`.
2. Set up the backend:

   ```bash
   git clone <repo-url> && cd AdjustR-v2/backend
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   # install a CUDA build of PyTorch (pick your CUDA version at pytorch.org):
   pip install torch --index-url https://download.pytorch.org/whl/cu124
   ```

3. Start the server:

   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

4. Verify: `curl localhost:8000/api/models` should report
   `"id": "locate_anything", "available": true`.

The first assessment downloads the ~7 GB model from Hugging Face and loads it
once; subsequent requests reuse it.

## Option B — RunPod

1. Create a pod from the **PyTorch** template (any GPU with ≥ 8 GB VRAM; an
   RTX A4000 or L4 is plenty).
2. In the pod's web terminal, follow the Option A steps (skip the driver —
   the pod has one). Expose port 8000 via RunPod's HTTP port mapping.
3. Point the frontend at the pod:

   ```bash
   cd frontend
   NEXT_PUBLIC_API_URL=https://<pod-id>-8000.proxy.runpod.net npm run dev
   ```

## Option C — Google Colab (free T4)

Run in a notebook with GPU runtime (Runtime → Change runtime type → T4):

```python
!git clone <repo-url> && cd AdjustR-v2/backend && pip install -q -r requirements.txt
# expose the API with a tunnel, e.g. cloudflared:
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O cloudflared && chmod +x cloudflared
!cd AdjustR-v2/backend && nohup uvicorn app.main:app --port 8000 &
!./cloudflared tunnel --url http://localhost:8000 --no-autoupdate
```

Use the printed `trycloudflare.com` URL as `NEXT_PUBLIC_API_URL`.

## How the fallback works

The backend checks `torch.cuda.is_available()` per request
(`app/services/pipeline.py::resolve_model`). When you select Locate Anything
without CUDA, the assessment is produced by the deterministic stub backend and
the report is labeled `meta.mode = "demo"` — the UI shows an explicit
demo-mode banner so stub results can never be mistaken for real inference.

## Benchmarking on the GPU host

Once real inference works, reproduce the LocateAnything-vs-YOLO comparison:

```bash
cd backend
python -m benchmarks.run --annotations <coco>/_annotations.coco.json \
  --images <coco>/images --backends locate_anything yolov5 --limit 200 \
  --out benchmarks/results
```
