import Link from "next/link";
import Flow from "./flow";

const STEPS = [["📷", "Old photo"], ["🩹", "Scratches"], ["🧹", "Grain"], ["🎨", "Colour"], ["✨", "Restored"]];

export default function Home() {
  return (
    <>
      <div className="hero">
        <h1>Bring an old photo back,<br /><span>see it before and after</span></h1>
        <p>Upload a faded, scratched photo. Get a cleaner one in seconds.</p>
      </div>
      <div className="actions">
        <Link className="button primary" href="/restore">🖼️ Restore a photo</Link>
        <Link className="button" href="/design">🗺️ See the system design</Link>
      </div>
      <Flow steps={STEPS} />
    </>
  );
}
