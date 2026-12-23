import { Fragment } from "react";

export default function Flow({ steps }) {
  return (
    <div className="flow">
      {steps.map(([icon, title], i) => (
        <Fragment key={title}>
          {i > 0 && <div className="arrow">→</div>}
          <div className="step"><div className="icon">{icon}</div><h3>{title}</h3></div>
        </Fragment>
      ))}
    </div>
  );
}
