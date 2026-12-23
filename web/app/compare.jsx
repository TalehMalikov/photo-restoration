"use client";

import { useState } from "react";

export default function Compare({ before = "/example-before.jpg", after = "/example-after.jpg", name = "Example: a 1940 family photo with damage added", busy = false }) {
  const [split, setSplit] = useState(50);
  return (
    <div className={busy ? "compare busy" : "compare"}>
      <img src={after} alt={`${name}, restored`} />
      <img src={before} alt={`${name}, before`} style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }} />
      <div className="line" style={{ left: `${split}%` }} />
      <b className="tag before">Before</b><b className="tag after">After</b>
      <input type="range" min="0" max="100" value={split} onChange={event => setSplit(+event.target.value)} aria-label="Compare before and after" />
    </div>
  );
}
