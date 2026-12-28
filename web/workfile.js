// The tool's working file, locked with a password. How it is locked is in design/workfile.js, shared by all the tools;
// the name keeps one tool from opening another's file, and must not change or the files already saved stop opening.
import { workfile } from "./design/workfile.js";

export { MIN_PASSWORD } from "./design/workfile.js";
export const { lock, unlock } = workfile("employee-survey");
