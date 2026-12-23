import Link from "next/link";
import Compare from "./compare";

const STEPS = ["The old photo", "Fewer scratches", "Less grain", "Colour back"];

export default function Home() {
  return (
    <section className="hero">
      <div>
        <h1>Old photos, <mark>brought back</mark></h1>
        <p>Upload a faded, scratched photo and get a cleaner one back in seconds.</p>
        <Link className="button primary" href="/restore">Restore a photo</Link>
        <Link className="more" href="/design">How it works →</Link>
        <ol className="film">
          {STEPS.map((title, i) => <li key={title}><img src={`/step-${i}.jpg`} alt="" /><b>{title}</b></li>)}
        </ol>
      </div>
      <div className="print"><Compare /></div>
    </section>
  );
}
