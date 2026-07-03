import { useEffect, useState } from "react";
import { useRouter } from "next/router";
import Head from "next/head";
import Link from "next/link";
import {
  ModelId,
  ModelInfo,
  fetchModels,
  setSelectedModel,
} from "@/services/api";

export default function ModelSelectPage() {
  const router = useRouter();
  const [models, setModels] = useState<ModelInfo[] | null>(null);
  const [online, setOnline] = useState<boolean>(true);

  useEffect(() => {
    fetchModels().then(({ models, online }) => {
      setModels(models);
      setOnline(online);
    });
  }, []);

  const choose = (model: ModelId) => {
    setSelectedModel(model);
    router.push("/upload");
  };

  const locate = models?.find((m) => m.id === "locate_anything");

  return (
    <main className="mx-auto max-w-xl px-4 py-16">
      <Head>
        <title>AdjustR — Choose a model</title>
      </Head>
      <h1 className="text-3xl font-semibold">AdjustR</h1>
      <p className="mt-1 text-sm text-gray-600">
        AI property damage assessment. Choose the vision model to analyze your
        photos with — you can switch at any time.
      </p>

      {!online && (
        <div className="mt-6 rounded-md border border-blue-200 bg-blue-50 p-3 text-sm text-blue-900">
          No inference backend detected — the app is running{" "}
          <strong>fully in your browser</strong>. Everything works, and the
          five sample photos return verified findings; other images get
          clearly-labeled demo output. Connect a backend for real inference.
        </div>
      )}

      <div className="mt-8 space-y-4">
        <div
          role="button"
          tabIndex={0}
          onClick={() => choose("locate_anything")}
          className="cursor-pointer w-full rounded-lg border border-gray-300 p-5 text-left hover:border-blue-500 hover:shadow-sm"
        >
          <h2 className="text-xl font-medium">NVIDIA Locate Anything 3B</h2>
          <p className="mt-1 text-sm text-gray-600">
            Open-vocabulary vision-language grounding — detects damage directly
            from natural-language descriptions. The model this project is built
            around.
          </p>
          <div className="mt-3 rounded-md border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
            Requires an NVIDIA CUDA GPU (~7 GB VRAM) — it cannot run on most
            laptops, including Macs.
            {locate && !locate.available && (
              <> This machine has no CUDA GPU, so selecting it runs a
              built-in <strong>demo mode</strong> instead of real inference.</>
            )}{" "}
            <Link
              href="/gpu-guide"
              className="font-medium text-blue-700 hover:underline"
              onClick={(e) => e.stopPropagation()}
            >
              GPU setup guide →
            </Link>
          </div>
        </div>

        <div
          role="button"
          tabIndex={0}
          onClick={() => choose("yolov5")}
          className="cursor-pointer w-full rounded-lg border border-gray-300 p-5 text-left hover:border-blue-500 hover:shadow-sm"
        >
          <h2 className="text-xl font-medium">YOLOv5</h2>
          <p className="mt-1 text-sm text-gray-600">
            The classic closed-set object detector this project originally
            used. Runs in real time on any machine — kept as the baseline the
            benchmark measures Locate Anything against.
          </p>
          {!online && (
            <p className="mt-2 text-xs text-gray-500">
              Needs a running backend for real inference; without one it uses
              the in-browser demo engine.
            </p>
          )}
        </div>
      </div>
    </main>
  );
}
