import Tabs from "./tabs";

export const metadata = { title: "System design · Photo Restoration" };

const REPO = "https://github.com/TalehMalikov/photo-restoration/blob/main/";

const CHOICES = [
  ["📣", "Announce, don't call", "Restoring doesn't know emails or archives exist, so they can fail without touching it.", "docs/architecture/adr-002-bounded-contexts.md"],
  ["⏰", "A timer per photo", "Waiting to archive uses no running server, for minutes or for days.", "docs/architecture/adr-003-archive-delay-mechanism.md"],
  ["🛟", "Copy first, delete last", "If archiving fails halfway, the photo exists twice. It is never lost.", "docs/architecture/adr-005-consistency-failure-modes.md"],
  ["⚡", "Fast first, then standard", "If AWS is too busy for a fast retrieval, it falls back by itself.", "docs/architecture/adr-004-glacier-retrieval-fallback.md"],
];

export default function Design() {
  return (
    <>
      <div className="title"><h1>System design</h1></div>
      <p className="notice">☁️ The full AWS design, built and running locally in Docker, not deployed to AWS. This website runs only the restorer.</p>
      <div className="choices">
        {CHOICES.map(([icon, title, text, path]) => <p key={title}><span>{icon}</span><b>{title}.</b> {text} <a href={REPO + path}>Why</a></p>)}
      </div>
      <Tabs />
    </>
  );
}
