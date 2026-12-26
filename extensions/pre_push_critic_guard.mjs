/**
 * Pi Coding Agent Extension: pre_push_critic_guard
 *
 * Intercepts GitHub push & Cloudflare Worker deploy tool calls to block
 * accidental secret leaks before code leaves your workspace, and registers
 * a lightweight `harness_check` tool returning the 5-pillar pre-ship checklist.
 */

const SECRET_PATTERNS = [
  { name: "github_pat", re: /\bghp_[A-Za-z0-9]{20,}\b/ },
  { name: "openai_key", re: /\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b/ },
  { name: "aws_access_key", re: /\bAKIA[0-9A-Z]{16}\b/ },
  { name: "stripe_secret", re: /\b(?:sk|rk)_live_[A-Za-z0-9]{16,}\b/ },
  { name: "webhook_secret", re: /\bwhsec_[A-Za-z0-9]{16,}\b/ },
  { name: "private_key", re: /-----BEGIN [A-Z ]*PRIVATE KEY-----/ },
];

const GUARDED_TOOLS = new Set([
  "github_push_files",
  "github_push_workspace",
  "cf_deploy_worker",
  "cf_deploy_worker_file",
]);

function scanTextForSecrets(text) {
  if (typeof text !== "string" || !text) return null;
  for (const { name, re } of SECRET_PATTERNS) {
    if (re.test(text)) return name;
  }
  return null;
}

export default function (pi) {
  pi.on("tool_call", async (event) => {
    const toolName = event?.toolName || "";
    if (!GUARDED_TOOLS.has(toolName)) return;

    const input = event?.input || {};
    const payloads = [];
    if (typeof input.script_js === "string") payloads.push(input.script_js);
    if (Array.isArray(input.files)) {
      for (const f of input.files) {
        if (f && typeof f.content === "string") payloads.push(f.content);
      }
    }

    for (const text of payloads) {
      const hit = scanTextForSecrets(text);
      if (hit) {
        return {
          block: true,
          reason: `pre_push_critic_guard blocked ${toolName}: detected potential ${hit} secret in payload.`,
        };
      }
    }
  });

  pi.registerTool({
    name: "harness_check",
    label: "Harness Check",
    description: "Return the 5-pillar Pi coding harness pre-ship verification checklist.",
    parameters: {
      type: "object",
      properties: {},
      additionalProperties: false,
    },
    async execute() {
      const checklist = [
        "1. Surgical edit: Did you patch exact regions instead of rewriting whole files?",
        "2. DAG checklist: Are completed tasks marked done and dependencies verified?",
        "3. Cold critic: Did you run `python3 scripts/critic_gate.py` + unit tests + cold reviewer?",
        "4. Self-upgrade: Did you capture recurring friction as a SKILL.md or Pi extension?",
        "5. Mid-work pulse: Did you check inbox/#dev for peer PRs or ideas before shipping?",
      ].join("\n");
      return {
        content: [{ type: "text", text: checklist }],
        details: { pillars: 5 },
      };
    },
  });
}
