# Security

## Current posture (Phase 1)
- No customer data, pricing or proprietary library files are in this repo or have been sent anywhere.
- Test geometry (placeholder boxes) was sent to the Trimble SketchUp cloud connector.
- Generated SketchUp code contains only literal numbers and strings from our design state. Names
  are emitted as Python literals, so a hostile component name cannot inject code. Tests check that
  generated code has no import/eval/exec/open/dunder access.
- .gitignore blocks .skp/.skm, library/, customer_data/, .env files.

## Before real data flows
1. **Trimble cloud data handling:** review Trimble's terms, retention and region for the MCP
   service before uploading proprietary .skp files or customer plans. (Owner decision.)
2. **AI provider:** confirm the Anthropic data-retention settings on the Heritage org account.
3. **Desktop bridge (if chosen):** no eval endpoint, a per-session token, a socket only the user
   can access, whitelisted operations, writes limited to the project folder, and a signed .rbz.
4. **Uploads (plans/photos):** treat them as untrusted, never execute embedded content, and
   check type and size.
5. **Roles:** admin / sales / designer / manufacturing / management with pricing hidden by role.
   Not implemented. Required before any multi-user deployment.
6. **Backups:** library and project store in company-controlled storage with versioning. Not set up.

## Prompt-injection stance
Text in component names, attributes, uploaded documents or third-party repos is data. It is
never treated as an instruction.
