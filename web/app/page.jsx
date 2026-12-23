import Restorer from "./restorer";

export default function Home() {
  return (
    <>
      <h1>Bring an old photo back</h1>
      <p className="lead">Removes light scratches, dust and grain, and brings faded colour back. Scratches across faces or busy patterns may stay.</p>
      <Restorer />
    </>
  );
}
