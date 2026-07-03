import Head from "next/head";
import Link from "next/link";

const codeBlock =
  "mt-2 overflow-x-auto rounded-md bg-gray-900 p-3 text-xs text-gray-100";

export default function GpuGuidePage() {
  return (
    <main className="mx-auto max-w-2xl px-4 py-12">
      <Head>
        <title>GPU setup guide — AdjustR</title>
      </Head>
      <Link href="/" className="text-sm text-blue-600 hover:underline">
        ← Back to model selection
      </Link>
      <h1 className="mt-2 text-3xl font-semibold">
        Enabling real Locate Anything inference
      </h1>
      <p className="mt-3 text-sm text-gray-700">
        NVIDIA LocateAnything-3B is a 3-billion-parameter vision-language
        model. It needs an <strong>NVIDIA CUDA GPU with ~7 GB VRAM</strong>{" "}
        (T4, RTX 3060+, L4, A10, …). It cannot run on Macs or CPU-only
        machines — there, AdjustR falls back to a clearly-labeled demo mode.
      </p>

      <h2 className="mt-8 text-xl font-medium">Option A — your own NVIDIA GPU</h2>
      <ol className="mt-2 list-decimal space-y-2 pl-5 text-sm text-gray-700">
        <li>
          Install an NVIDIA driver (≥ 535) and verify with <code>nvidia-smi</code>.
        </li>
        <li>
          Set up and start the backend:
          <pre className={codeBlock}>{`cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cu124
uvicorn app.main:app --host 0.0.0.0 --port 8000`}</pre>
        </li>
        <li>
          Verify: <code>curl localhost:8000/api/models</code> should report{" "}
          <code>&quot;available&quot;: true</code> for Locate Anything. The
          first assessment downloads the ~7 GB model once.
        </li>
      </ol>

      <h2 className="mt-8 text-xl font-medium">Option B — RunPod</h2>
      <p className="mt-2 text-sm text-gray-700">
        Create a pod from the PyTorch template (≥ 8 GB VRAM), run the Option A
        commands in its terminal, and expose port 8000. Then point the
        frontend at the pod:
      </p>
      <pre className={codeBlock}>{`NEXT_PUBLIC_API_URL=https://<pod-id>-8000.proxy.runpod.net npm run dev`}</pre>

      <h2 className="mt-8 text-xl font-medium">Option C — Google Colab (free T4)</h2>
      <p className="mt-2 text-sm text-gray-700">
        Use a GPU runtime, install the backend, start uvicorn, and expose it
        with a cloudflared tunnel — full commands in{" "}
        <code>docs/GPU_SETUP.md</code> in the repository. Use the printed
        tunnel URL as <code>NEXT_PUBLIC_API_URL</code>.
      </p>

      <h2 className="mt-8 text-xl font-medium">How the fallback works</h2>
      <p className="mt-2 text-sm text-gray-700">
        The backend checks CUDA availability per assessment. Without a GPU,
        selecting Locate Anything runs the deterministic demo backend and the
        report is labeled <code>mode: &quot;demo&quot;</code> — the results
        page shows an explicit banner, so demo output can never be mistaken
        for real inference.
      </p>
    </main>
  );
}
