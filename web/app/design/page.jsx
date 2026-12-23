import Flow from "../flow";
import Tabs from "./tabs";

export const metadata = { title: "System design · Photo Restoration" };

const STEPS = [["👤", "User"], ["🪣", "S3"], ["📬", "Queue"], ["🛠️", "Worker"], ["✉️", "Email"]];

export default function Design() {
  return (
    <>
      <div className="title"><h1>System design</h1></div>
      <p className="notice">☁️ The full AWS design, built and running locally in Docker, not deployed to AWS. This website runs only the restorer.</p>
      <Flow steps={STEPS} />
      <Tabs />
    </>
  );
}
