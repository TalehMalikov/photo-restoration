import Restorer from "./restorer";

export const metadata = { title: "Restore · Photo Restoration" };

export default function Restore() {
  return (
    <>
      <div className="title"><h1>Restore</h1></div>
      <p className="notice">🔒 Your photo is never stored. Scratches across faces or busy patterns may stay.</p>
      <Restorer />
    </>
  );
}
