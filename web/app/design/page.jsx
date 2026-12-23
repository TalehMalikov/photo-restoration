import Tabs from "./tabs";

export const metadata = { title: "System design · Photo Restoration" };

const REPO = "https://github.com/TalehMalikov/photo-restoration/blob/main/";

const CHOICES = [
  ["📣", "Announce, don't call", "When a photo is done, the worker announces it and moves on. The email service listens for that by itself, so if email breaks, restoring still works. Another listener can be added without changing the worker.", "docs/architecture/adr-002-bounded-contexts.md"],
  ["⏰", "A timer per photo", "Free photos stay ready to download for a while before they are archived. A server that sleeps until then costs money, and queues can only delay 15 minutes. So each photo gets its own one-time timer, which waits for minutes or days with nothing running.", "docs/architecture/adr-003-archive-delay-mechanism.md"],
  ["🛟", "Copy first, delete last", "Archiving takes several steps, and any of them can fail. Instead of building an undo system, the steps run in a safe order: copy, record, then delete. The worst case is a photo stored twice, never a lost one.", "docs/architecture/adr-005-consistency-failure-modes.md"],
  ["⚡", "Fast first, then standard", "After an upgrade, archived photos have to come back. Fast retrieval takes minutes, but AWS can refuse it when busy; standard takes hours. The system tries fast, then switches to standard by itself, so nobody has to retry when AWS is busy.", "docs/architecture/adr-004-glacier-retrieval-fallback.md"],
];

export default function Design() {
  return (
    <>
      <div className="title"><h1>System design</h1></div>
      <p className="notice">☁️ The full AWS design, built and running locally in Docker, not deployed to AWS. This website runs only the restorer.</p>
      <div className="choices">
        {CHOICES.map(([icon, title, text, path]) => (
          <div key={title}><h3>{icon} {title}</h3><p>{text} <a href={REPO + path}>Full version on GitHub</a></p></div>
        ))}
      </div>
      <Tabs />
    </>
  );
}
