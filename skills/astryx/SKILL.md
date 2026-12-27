---
name: astryx
description: "Use for Meta Astryx React components, templates, design tokens and theming when the project uses @astryxdesign or the user asks for Astryx. 아스트릭스 디자인 시스템으로 React 화면을 만들거나 검토할 때 사용합니다."
---

# Astryx for an existing or new React project

1. Inspect the nearest package manifest, lockfile, project instructions and a sibling screen. Preserve the current design system. If Astryx is absent, offer a component mapping first. Do not migrate an app just because it uses React.
2. Prefer the local CLI in `node_modules/.bin/astryx` (`astryx.cmd` in PowerShell). Check that Core and CLI versions match. If absent, show the proposed project-local packages and obtain approval before installing, running `init`, or changing agent instructions. For a clean trial use Node >=22.13 and the tested pair `@astryxdesign/core@0.7.36`, `@astryxdesign/cli@0.7.36`. Check the project's theme and StyleX setup separately. Never install globally. Run the CLI only from a project with both packages declared in package.json. Even a lookup outside that context can create a second user skill and a Claude link. If another Astryx entry is detected, report it before changing any user settings.
3. For a page run `astryx build "<short purpose>"` through that local executable. Inspect the suggested template in a new, unused path before adapting it. For a smaller change use `astryx search "Button"`, then `astryx component Button` or `astryx docs <topic>`. Match the project's version, documented props and tokens. Keep existing state handlers and accessible names.
4. Run the project's type check and build. Check keyboard focus, disabled states, narrow layout and theme contrast. Report the component choices, files changed and checks actually run. If the CLI is missing, label the proposed mapping as unverified.

[Meta Astryx documentation and setup](https://github.com/meta/astryx)
