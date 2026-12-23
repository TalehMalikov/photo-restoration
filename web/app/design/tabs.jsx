"use client";

import { useState } from "react";

const REPO = "https://github.com/TalehMalikov/photo-restoration/blob/main/";

const JOURNEY = [
  ["🔑", "Sign in", "The user signs in and gets a signed session cookie.", ["Identity API", "RDS"]],
  ["⬆️", "Upload", "The photo goes straight to storage through a short-lived link.", ["S3"]],
  ["📬", "Queue", "The job waits its turn, so a rush makes the line longer, not the site slower.", ["DynamoDB", "SNS", "SQS"]],
  ["🛠️", "Restore", "A worker takes the job, repairs the photo and saves the result.", ["ECS Fargate", "S3"]],
  ["✉️", "Email", "The user gets a link to the before and after.", ["SNS", "SES"]],
  ["🧊", "Archive", "After a while, free users' photos move to cheap cold storage. Premium ones stay.", ["EventBridge", "S3 Glacier"]],
  ["⭐", "Upgrade", "Paying for Premium brings archived photos back.", ["Stripe", "SNS", "Lambda"]],
];

const CHOICES = [
  ["📣", "Announce, don't call", "Restoring doesn't know emails or archives exist, so they can fail without touching it.", "docs/architecture/adr-002-bounded-contexts.md"],
  ["⏰", "A timer per photo", "Waiting to archive uses no running server, for minutes or for days.", "docs/architecture/adr-003-archive-delay-mechanism.md"],
  ["🛟", "Copy first, delete last", "If archiving fails halfway, the photo exists twice. It is never lost.", "docs/architecture/adr-005-consistency-failure-modes.md"],
  ["⚡", "Fast first, then standard", "If AWS is too busy for a fast retrieval, it falls back by itself.", "docs/architecture/adr-004-glacier-retrieval-fallback.md"],
];

function Journey() {
  return JOURNEY.map(([icon, title, text, parts]) => (
    <div className="card journey" key={title}>
      <div className="icon">{icon}</div>
      <div><h3>{title}</h3><p>{text}</p></div>
      <div className="parts">{parts.map(part => <code key={part}>{part}</code>)}</div>
    </div>
  ));
}

function Architecture() {
  return (
    <>
      <p className="note">Orange: compute. Green: file storage. Blue: databases. Pink: events and email. Select it to open it full size.</p>
      <a className="card diagram" href="/diagram.svg"><img src="/diagram.svg" alt="Architecture diagram: the browser calls the Restoration, Identity and Billing APIs; events through SNS and SQS drive the restorer worker, emails, archiving to S3 Glacier and bringing photos back." /></a>
    </>
  );
}

function Decisions() {
  return (
    <div className="choices">
      {CHOICES.map(([icon, title, text, path]) => (
        <div className="card" key={title}><div className="icon">{icon}</div><h3>{title}</h3><p>{text}</p><a href={REPO + path}>Read the decision</a></div>
      ))}
    </div>
  );
}

const TABS = [["journey", "📷 A photo's journey", Journey], ["architecture", "🗺️ Architecture", Architecture], ["decisions", "💡 Decisions", Decisions]];

export default function Tabs() {
  const [tab, setTab] = useState("journey");
  const Shown = TABS.find(([id]) => id === tab)[2];
  return (
    <>
      <div className="tabs" role="tablist">
        {TABS.map(([id, title]) => <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}>{title}</button>)}
      </div>
      <div role="tabpanel"><Shown /></div>
    </>
  );
}
