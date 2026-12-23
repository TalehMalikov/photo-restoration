"use client";

import { useState } from "react";
import Flow from "../flow";
import Architecture from "./architecture";

const JOURNEY = [
  ["🔑", "Sign in", "The user signs in and gets a signed session cookie.", ["Identity API", "RDS"]],
  ["⬆️", "Upload", "The photo goes straight to storage through a short-lived link.", ["S3"]],
  ["📬", "Queue", "The job waits its turn, so a rush makes the line longer, not the site slower.", ["DynamoDB", "SNS", "SQS"]],
  ["🛠️", "Restore", "A worker takes the job, repairs the photo and saves the result.", ["ECS Fargate", "S3"]],
  ["✉️", "Email", "The user gets a link to the before and after.", ["SNS", "SES"]],
  ["🧊", "Archive", "After a while, free users' photos move to cheap cold storage. Premium ones stay.", ["EventBridge", "S3 Glacier"]],
  ["⭐", "Upgrade", "Paying for Premium brings archived photos back.", ["Stripe", "SNS", "Lambda"]],
];

const STEPS = [["👤", "User"], ["🪣", "S3"], ["📬", "Queue"], ["🛠️", "Worker"], ["✉️", "Email"]];

function Journey() {
  return (
    <>
      <Flow steps={STEPS} />
      {JOURNEY.map(([icon, title, text, parts]) => (
        <div className="card journey" key={title}>
          <div className="icon">{icon}</div>
          <div><h3>{title}</h3><p>{text}</p></div>
          <div className="parts">{parts.map(part => <code key={part}>{part}</code>)}</div>
        </div>
      ))}
    </>
  );
}

const TABS = [["architecture", "🗺️ Architecture", Architecture], ["journey", "📷 Journey", Journey]];

export default function Tabs() {
  const [tab, setTab] = useState("architecture");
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
