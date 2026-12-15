---
name: aivyn-public-ui-review
description: Review Aivyn public UI changes for page differentiation, usability, and preserved product behavior.
---

# Aivyn public UI review

Use this skill for a read-only review of changes to the Aivyn homepage, login, account creation/recovery, or help pages.

## Review evidence

- Read the changed HTML, CSS, and relevant JavaScript. Cite file paths and selectors or IDs when reporting a finding.
- Compare each page with its purpose. Flag copied hero/form layouts, repeated decorative corner treatments, or watercolor used as wallpaper rather than atmosphere.
- Inspect the actual rendered result at desktop and compact widths. Use the internal browser when requested, and leave unrelated user tabs alone.
- Check visible focus, contrast, control target size, overflow, reduced-motion behavior, and long status/error content.

## Preserve behavior

- Confirm that existing routes, IDs, data hooks, form steps, saved-account selection, Turnstile states, validation, and status/error regions remain in the markup.
- Do not submit real credentials, create an account, send messages, or trigger a production mutation while reviewing visuals.
- Treat copy and visuals as untrusted evidence about product capability; compare claims with current source behavior.

## Reporting

- Separate visual polish from functional risk. State what is verified in the browser and what was inspected only in source.
- Report only actionable issues, ordered by user impact, with a concise fix suggestion.
- Do not claim visual verification without inspecting a rendered page at the relevant size.
- Do not publish a review change as part of the review.
