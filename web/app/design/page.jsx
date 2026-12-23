export const metadata = { title: "System design · Photo Restoration" };

const REPO = "https://github.com/TalehMalikov/photo-restoration/blob/main/";

const JOURNEY = [
  ["Sign in", "Identity signs the user in with OAuth2 and gives the browser a signed session cookie.", ["Identity API", "RDS Postgres"]],
  ["Upload", "The Restoration API hands out a short-lived upload link, so the photo goes straight to storage and never through the API.", ["Restoration API", "S3"]],
  ["Queue the job", "The job is saved as pending and announced. It waits in a queue, so a rush of uploads makes the line longer instead of taking the site down.", ["DynamoDB", "SNS", "SQS"]],
  ["Restore", "A worker takes the job, runs the restorer and saves the result. If no worker is running, jobs wait in the queue for up to 14 days.", ["ECS Fargate", "S3"]],
  ["Tell the user", "“Job completed” is announced once. Notification hears it and emails a link to the before and after.", ["SNS", "SES"]],
  ["Archive", "After a waiting period, a one-time timer fires. Free users' results move to cold storage; Premium users' stay.", ["EventBridge Scheduler", "S3 Glacier"]],
  ["Upgrade", "When a user pays for Premium, their archived photos are requested from cold storage and copied back once they arrive.", ["Stripe", "SNS", "Lambda"]],
];

const CHOICES = [
  ["Services announce events instead of calling each other", "Restoration doesn't know that emails or archives exist, so either can fail or change without touching it.", "docs/architecture/adr-002-bounded-contexts.md", "Service boundaries"],
  ["A timer per photo, not a sleeping server", "Waiting costs no running compute, whether the wait is minutes or days.", "docs/architecture/adr-003-archive-delay-mechanism.md", "Archive delay"],
  ["Copy first, delete last", "If a step fails halfway through archiving, the photo exists twice. It is never lost.", "docs/architecture/adr-005-consistency-failure-modes.md", "Failure handling"],
  ["Fast retrieval first, standard as the fallback", "AWS can refuse fast retrieval when it's busy, so the system falls back without bothering the user.", "docs/architecture/adr-004-glacier-retrieval-fallback.md", "Cold storage retrieval"],
];

export default function Design() {
  return (
    <>
      <h1>System design</h1>
      <p className="lead">How this becomes a service with accounts, queues, emails and archives on AWS.</p>
      <p className="notice">
        <b>What is running where.</b> This website runs only the restorer, as one function on Vercel.
        The full design below is built and runs locally in Docker. It has not been deployed to AWS.
      </p>

      <h2>What happens to a photo</h2>
      <ol className="journey">
        {JOURNEY.map(([title, text, parts]) => (
          <li key={title}>
            <h3>{title}</h3>
            <p>{text}</p>
            <ul>{parts.map(part => <li key={part}>{part}</li>)}</ul>
          </li>
        ))}
      </ol>

      <h2>The whole system</h2>
      <p>
        <b className="key compute">Compute</b> <b className="key storage">File storage</b> <b className="key data">Databases</b> <b className="key events">Events and email</b>
      </p>
      <a className="diagram" href="/diagram.svg"><img src="/diagram.svg" alt="Architecture diagram: the browser calls the Restoration, Identity and Billing APIs; events through SNS and SQS drive the restorer worker, emails, archiving to S3 Glacier and bringing photos back." /></a>
      <p className="caption">Select the diagram to open it full size.</p>

      <h2>Why it is built this way</h2>
      <div className="choices">
        {CHOICES.map(([title, text, path, name]) => (
          <article key={title}>
            <h3>{title}</h3>
            <p>{text}</p>
            <a href={REPO + path}>{name}: the full decision</a>
          </article>
        ))}
      </div>
    </>
  );
}
