// The AWS design as cards on a fixed 1080 x 930 canvas, with the arrows drawn behind them.
// Positions are x, y, width, height in pixels.
const CARDS = [
  { at: [0, 48, 200, 142], color: "purple", icon: "👤", name: "You", text: "Sign in and choose a photo in the browser." },
  { at: [0, 222, 200, 166], color: "amber", icon: "🌐", name: "Outside", tags: ["Globus", "Stripe"], text: "Check the login and take the payment." },
  { at: [256, 48, 460, 340], color: "green", icon: "🖥️", name: "APIs", tags: ["FastAPI", "ECS Fargate"], text: "Three small services behind one address.",
    parts: [["🚪", "Load balancer", "picks the service"], ["🖼️", "Restoration", "upload links, jobs"], ["🔑", "Identity", "who you are"], ["💳", "Billing", "Free or Premium"]] },
  { at: [806, 48, 250, 340], color: "blue", icon: "🗄️", name: "Databases", tags: ["DynamoDB", "Postgres"], text: "Jobs, subscriptions and archive records in DynamoDB. Accounts in Postgres." },
  { at: [256, 468, 210, 180], color: "indigo", icon: "📬", name: "Queue", tags: ["SNS", "SQS"], text: "Holds each job until a worker is free." },
  { at: [526, 468, 220, 180], color: "pink", icon: "🛠️", name: "Worker", tags: ["Fargate", "OpenCV"], text: "Repairs the photo, then announces it is done." },
  { at: [836, 468, 220, 180], color: "blue", icon: "🪣", name: "Photos", tags: ["S3"], text: "Before and after. Uploads come straight here, not through the APIs." },
  { at: [0, 728, 200, 142], color: "purple", icon: "📥", name: "Your inbox", text: "A link to see the before and after." },
  { at: [256, 728, 210, 180], color: "indigo", icon: "✉️", name: "Email", tags: ["SES"], text: "Hears that the job is done and writes to you." },
  { at: [526, 728, 220, 180], color: "pink", icon: "⏰", name: "Archiver", tags: ["EventBridge", "Lambda"], text: "Moves free users' photos out, and back after an upgrade." },
  { at: [836, 728, 220, 180], color: "blue", icon: "🧊", name: "Cold storage", tags: ["S3 Glacier"], text: "Cheap, slow storage for archived photos." },
];

const ARROWS = [
  "M200 119H252", "M256 305H204", "M716 218H802", // you, outside, databases
  "M361 388V464", "M466 558H522", "M746 538H832", "M832 578H750", "M716 468L802 392", // queue, worker, photos, job status
  "M560 648L440 724", "M636 648V724", "M256 799H204", // done, timer, inbox
  "M746 798H832", "M832 838H750", "M746 736L838 652", // cold storage and back, photos
];

const LABELS = [[375, 418, "new job"], [768, 510, "save"], [768, 588, "read"], [776, 432, "status"], [412, 672, "done"], [648, 676, "timer"],
  [757, 770, "archive"], [757, 848, "thaw"], [806, 690, "move"]];

const TITLES = [[0, 14, "① When you upload"], [0, 694, "② When it's ready"]];

export default function Architecture() {
  return (
    <>
      <div className="scroll">
        <div className="canvas">
          <div className="cloud"><b>☁️ On AWS</b></div>
          <svg width="1080" height="930" aria-hidden="true">
            <defs><marker id="tip" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L10 5L0 10z" /></marker></defs>
            {ARROWS.map(d => <path key={d} d={d} markerEnd="url(#tip)" />)}
          </svg>
          {TITLES.map(([left, top, text]) => <h4 key={text} style={{ left, top }}>{text}</h4>)}
          {LABELS.map(([left, top, text]) => <span className="label" key={text} style={{ left, top }}>{text}</span>)}
          {CARDS.map(({ at: [left, top, width, height], color, icon, name, tags = [], text, parts }) => (
            <div className={`node ${color}`} key={name} style={{ left, top, width, height }}>
              <div className="head">
                <i>{icon}</i>
                <div><h3>{name}</h3>{tags.map(tag => <em key={tag}>{tag}</em>)}</div>
              </div>
              <p>{text}</p>
              {parts && <div className="inside">{parts.map(([icon, name, text]) => <div key={name}><i>{icon}</i><div><b>{name}</b><small>{text}</small></div></div>)}</div>}
            </div>
          ))}
        </div>
      </div>
      <p className="note"><a href="/diagram.svg">Open the detailed diagram</a> with every topic, queue and table.</p>
    </>
  );
}
