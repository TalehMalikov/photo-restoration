"use client";

import { useEffect, useRef, useState } from "react";
import Compare from "../compare";

const MAX_SIDE = 2000;
const MAX_BYTES = 4_000_000; // the server accepts slightly more

// Shrinks the photo in the browser, so a big scan still fits in one request.
async function prepare(file) {
  let bitmap;
  try {
    bitmap = await createImageBitmap(file);
  } catch {
    throw new Error("This browser can't open that file. Try a JPG, PNG or WebP.");
  }
  const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(bitmap.width * scale));
  canvas.height = Math.max(1, Math.round(bitmap.height * scale));
  const context = canvas.getContext("2d");
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  for (const quality of [0.95, 0.85, 0.7]) {
    const blob = await new Promise(done => canvas.toBlob(done, "image/jpeg", quality));
    if (blob && blob.size <= MAX_BYTES) return blob;
  }
  throw new Error("That photo is too large. Try a smaller one.");
}

async function restore(photo) {
  let response;
  try {
    response = await fetch("/api/restore", { method: "POST", body: photo, headers: { "Content-Type": "image/jpeg" } });
  } catch {
    throw new Error("Couldn't reach the server. Check your connection and try again.");
  }
  if (response.ok) return response.blob();
  const isOurs = response.status < 500 && response.headers.get("Content-Type")?.startsWith("text/plain");
  throw new Error(isOurs ? await response.text() : "The restorer had a problem. Please try again.");
}

export default function Restorer() {
  const [photo, setPhoto] = useState(null); // null shows the example
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const input = useRef(null);

  useEffect(() => () => { if (photo) [photo.before, photo.after].forEach(url => url && URL.revokeObjectURL(url)); }, [photo]);

  async function choose(file) {
    if (!file || busy) return;
    setError("");
    setBusy(true);
    try {
      const before = await prepare(file);
      const after = await restore(before);
      setPhoto({ before: URL.createObjectURL(before), after: URL.createObjectURL(after), name: file.name.replace(/\.[^.]+$/, "") });
    } catch (problem) {
      setError(problem.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section
      className={dragging ? "restorer dragging" : "restorer"}
      onDragOver={event => { event.preventDefault(); setDragging(true); }}
      onDragLeave={event => { if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false); }}
      onDrop={event => { event.preventDefault(); setDragging(false); choose(event.dataTransfer.files[0]); }}
    >
      <div className="actions">
        <button className="primary" disabled={busy} onClick={() => input.current.click()}>
          {busy ? "Restoring your photo…" : photo ? "Restore another" : "Choose a photo"}
        </button>
        {photo && !busy && <a className="button" href={photo.after} download={`${photo.name}-restored.jpg`}>Download</a>}
        <span className="note">{busy ? "This takes a few seconds." : "or drop one here"}</span>
        <input ref={input} type="file" accept="image/jpeg,image/png,image/webp" hidden aria-label="Choose a photo"
          onChange={event => { choose(event.target.files[0]); event.target.value = ""; }} />
      </div>
      <p className="error" role="alert">{error}</p>

      <div className="print">
        {photo ? <Compare key={photo.after} before={photo.before} after={photo.after} name="Your photo" busy={busy} /> : <Compare busy={busy} />}
      </div>
      {!photo && (
        <p className="note">
          Example: <a href="https://www.loc.gov/item/2017877757/">Jack Whinery and his family, Pie Town, New Mexico</a>, 1940, Library of Congress.
          We added the damage; the restorer repaired it.
        </p>
      )}
    </section>
  );
}
