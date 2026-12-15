---
name: aivyn-watercolor-art-direction
description: Design and implement differentiated watercolor art direction for Aivyn public pages and account flows.
---

# Aivyn watercolor art direction

Use this skill when changing the Aivyn public website, sign-in, account creation, account recovery, or help pages in the frontend directory.

## Start from the product

- Inspect the current route markup, styles, scripts, and agents.md before designing. Treat current source and live user direction as the authority for behavior.
- Keep Aivyn's language short, human, and Brazilian Portuguese. Do not invent product abilities, account states, support promises, or connection behavior.
- Preserve element IDs, data hooks, ARIA live regions, form validation, focus movement, Turnstile, disabled/loading states, and destinations unless the task explicitly changes them.
- The Windows app already owns the visual watercolor background family in app/windows/Assets/Backgrounds/. Use its copied frontend assets when a page needs watercolor atmosphere.

## Build a distinct page for each purpose

- Home introduces the product with one broad watercolor stage, a readable product demonstration on paper, and a quieter flat-paper explanation section.
- Login is a calm access workspace. Keep the watercolor outside the credential surface; saved accounts, email, verification, password, errors, and progress belong on smooth high-contrast surfaces.
- Account creation is a three-step path. Give progress and field hierarchy the visual emphasis; do not clone the login card composition.
- Help is an editorial guide with clear links and short sections. Do not turn its contents into unsupported FAQ answers.
- Recovery stays honest about whether recovery is available; its status and call to action remain obvious.

## Use watercolor with restraint

- Treat watercolor as scenery, paper material, or one decorative illustration. Do not put strong texture under body copy, inputs, buttons, captcha, errors, or status messages.
- Keep decorative shapes out of control silhouettes. Buttons, inputs, selectables, and links need predictable, consistent hit areas and focus states; do not apply one alternating-corner motif to every surface.
- Give each page a distinct composition. Reuse palette and assets, not the same hero, mascot placement, or card arrangement.
- Keep the mascot as a character used with intention. Let typography, layout, color, and product details carry the rest of the page personality.
- Keep the palette disciplined around paper/ink plus the existing rust and watercolor teal accents. Do not reintroduce a black canvas into pages whose direction is paper.

## Assets and finish

- Check existing assets before generating new art. Generate a new asset only for a specific placement in the page design; avoid words, logos, controls, or UI in generated images.
- Record asset provenance in frontend/assets/watercolor/README.md when adding or replacing watercolor artwork.
- Inspect desktop and compact layouts at 1440, 1024, 768, and 390 CSS pixels. Keep targets comfortable, copy readable, and long errors/status text untruncated.
- Preserve visible keyboard focus and prefers-reduced-motion. Use real markup and CSS for interactions instead of baking controls into an image.
- Finish with a local preview and evidence-based visual inspection before proposing a production update. Do not publish each visual iteration automatically.

## Boundaries

- Never expose credentials, provider names, backend URLs, local paths, or implementation detail in public page copy.
- Do not launch, focus, or manipulate the user's Windows desktop app as part of design work unless the user explicitly asks for that interaction.
