import Restorer from "./restorer";

export const metadata = { title: "Restore · Photo Restoration" };

export default function Restore() {
  return (
    <>
      <h1>Restore a photo</h1>
      <p className="lead">Your photo is never stored. Scratches across faces or busy patterns may stay.</p>
      <Restorer />
    </>
  );
}
