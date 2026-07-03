import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/router";
import Head from "next/head";
import Link from "next/link";
import {
  MODEL_LABELS,
  ModelId,
  createAssessment,
  getSelectedModel,
  loadDemoImages,
} from "@/services/api";

export default function UploadPage() {
  const router = useRouter();
  const [model, setModel] = useState<ModelId | null>(null);
  const [files, setFiles] = useState<File[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const selected = getSelectedModel();
    if (!selected) {
      router.replace("/"); // model choice is the entry point
      return;
    }
    setModel(selected);
  }, [router]);

  const addFiles = useCallback((incoming: FileList | null) => {
    if (!incoming) return;
    setFiles((prev) => [...prev, ...Array.from(incoming)].slice(0, 15));
    setError(null);
  }, []);

  const loadDemo = async () => {
    setError(null);
    try {
      setFiles(await loadDemoImages());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load demo images");
    }
  };

  const submit = async () => {
    if (files.length === 0 || !model) return;
    setSubmitting(true);
    setError(null);
    try {
      const { id } = await createAssessment(files, model);
      router.push(`/results/${id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
      setSubmitting(false);
    }
  };

  if (!model) return null;

  return (
    <main className="mx-auto max-w-xl px-4 py-16">
      <Head>
        <title>Upload — AdjustR</title>
      </Head>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold">AdjustR</h1>
        <span className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-700">
          {MODEL_LABELS[model]} ·{" "}
          <Link href="/" className="text-blue-600 hover:underline">
            switch model
          </Link>
        </span>
      </div>
      <p className="mt-1 text-sm text-gray-600">
        Upload property photos (up to 15) for an AI damage assessment.
      </p>

      <label
        className="mt-6 flex cursor-pointer flex-col items-center rounded-lg border-2 border-dashed border-gray-300 p-10 text-sm text-gray-600 hover:border-gray-400"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          addFiles(e.dataTransfer.files);
        }}
      >
        Drag images here or click to browse
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple
          className="hidden"
          onChange={(e) => addFiles(e.target.files)}
        />
      </label>

      <button
        className="mt-3 w-full rounded-md border border-gray-300 py-2 text-sm text-gray-700 hover:bg-gray-50"
        onClick={loadDemo}
        type="button"
      >
        Try it with 5 sample damage photos
      </button>

      {files.length > 0 && (
        <ul className="mt-4 space-y-1 text-sm">
          {files.map((f, i) => (
            <li key={i} className="flex justify-between">
              <span className="truncate">{f.name}</span>
              <button
                className="ml-2 text-gray-400 hover:text-red-600"
                onClick={() => setFiles(files.filter((_, j) => j !== i))}
              >
                remove
              </button>
            </li>
          ))}
        </ul>
      )}

      {error && <p className="mt-4 text-sm text-red-600">{error}</p>}

      <button
        className="mt-6 w-full rounded-md bg-blue-600 py-2 text-white disabled:opacity-40"
        disabled={files.length === 0 || submitting}
        onClick={submit}
      >
        {submitting
          ? "Uploading…"
          : `Analyze ${files.length || ""} image${files.length === 1 ? "" : "s"}`}
      </button>
    </main>
  );
}
