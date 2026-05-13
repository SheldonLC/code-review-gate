#!/usr/bin/env node

const pkg = require("../package.json");
const installer = require("../install.js");

function printHelp() {
  console.log(`code-review-gate ${pkg.version}

Usage:
  code-review-gate install [--agent all|claude,opencode,gemini,codex,copilot] [--force]
  code-review-gate update  [--agent all|claude,opencode,gemini,codex,copilot]
  code-review-gate version
  code-review-gate help
`);
}

function main(argv) {
  const [command = "help", ...rest] = argv;
  switch (command) {
    case "install":
      return installer.main(rest);
    case "update":
      return installer.main(["--force", ...rest]);
    case "version":
      console.log(pkg.version);
      return 0;
    case "help":
    case "--help":
    case "-h":
      printHelp();
      return 0;
    default:
      console.error(`Unknown command: ${command}`);
      printHelp();
      return 1;
  }
}

process.exitCode = main(process.argv.slice(2));
