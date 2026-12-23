// The design page shows the repository's own diagram, so there is one copy to maintain.
import { copyFileSync } from "node:fs";

copyFileSync(new URL("../../docs/architecture/diagram.svg", import.meta.url), new URL("../public/diagram.svg", import.meta.url));
