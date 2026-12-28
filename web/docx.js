// The tool's Word documents, in its own colours. How a document is written is in design/docx.js, shared by all the tools.
import { word } from "./design/docx.js";

export const { writeDocx, toHtml } = word({ ink: "1B2F96", soft: "5B6072", line: "C9CEDF", fill: "E9ECFB" });
