# Licensing Notes

This document records the licensing posture of this repository's two dependencies that need a commercial license for some uses. It is a **documentation/compliance checkpoint, not a legal opinion** — a qualified legal/licensing review should still occur before production deployment.

## Duende.IdentityServer (and `.AspNetIdentity`, `.EntityFramework`, `.EntityFramework.Storage`, `.Storage`), version 7.4.15

Used by `src/Identity.API` as the OpenID Connect / OAuth2 provider.

- **License**: proprietary and source-available, under the [Duende Software License Agreement](https://duendesoftware.com/license) (the version effective 2026-12-07 was read for this note). The `LICENSE` file in the NuGet packages only refers to that agreement. Earlier revisions of this note described a Reciprocal Public License (RPL) 1.5 dual license; neither the package's `LICENSE` file nor the agreement mentions RPL.
- **Free use** (no fee):
  - Non-production use: development, testing, evaluation and personal projects.
  - Production use under the [Community Edition](https://duendesoftware.com/products/communityedition), which must be applied for, approved by Duende in writing and used with a license key. For-profit organizations qualify with less than $1M USD forecast annual gross revenue *and* access to less than $3M USD in capital; non-profit organizations and registered charities with an annual budget below $1M USD. It covers software you host on infrastructure you control; offering it as SaaS or redistributing IdentityServer to third parties is not covered.
- **Commercial license required** for any other production use.
- **Status for this repository**: `eShop` is a Microsoft reference/sample application, and building, running and testing it locally or in CI is non-production use. No license key is configured. **The repository owner still needs to confirm that this, and any Duende license or Community Edition approval relied on, covers version 7.4**; the confirmation dated 2026-10-13 was given for 7.3.2 against the earlier description. Any organization that deploys this code to production must obtain its own license or Community Edition approval before going live.

## MediatR, version 13.1.0

Used by `src/Ordering.Domain` for in-process domain events.

- **License**: As of **v13.0 (released 2025-07-02)**, MediatR moved from its prior permissive license to a dual license: [Reciprocal Public License (RPL) 1.5](https://github.com/jbogard/MediatR/blob/master/LICENSE) + a commercial license from [Lucky Penny Software](https://www.lucky-penny.io/).
- **Status for this repository**: The pin in `Directory.Packages.props` is `13.1.0`, which is already past the v13.0 license change — it does **not** predate the new licensing terms. (A stale `<!-- Before license change -->` comment previously sat above this pin and has been corrected; see the inline comment above the `MediatR` `<PackageVersion>` entry in `Directory.Packages.props`.)
- **Free-use tiers** (no commercial license required), per the [Lucky Penny Software Licensing FAQ](https://luckypennysoftware.com/faq):
  - Development, testing, evaluation, and classroom/educational use.
  - Production use under the **Community License**: for-profit organizations with less than $5,000,000 USD annual gross revenue *and* that have never received more than $10,000,000 USD in outside capital (VC/PE funding), or non-profit organizations with less than $5,000,000 USD annual budget.
  - Government and quasi-government agencies do **not** qualify for the Community License regardless of size.
- **Commercial license required** for production use by any organization exceeding those revenue/capital/budget thresholds, or by any government/quasi-government agency.
- **Status for this repository**: `eShop` is a Microsoft reference/sample application, not a revenue-generating product — the Community License free-use tier applies to this codebase as distributed. **Confirmed acceptable for this repository's reference/sample purpose as of 2026-10-13.** Any organization that forks this repository and deploys it to production must independently verify its own eligibility against the thresholds above before going live, and purchase a Lucky Penny Software commercial license if it does not qualify.

## Recommendation

MediatR's free-use tier, and Duende's free non-production use, are reasonably assumed to cover this repository's use as a public, non-commercial Microsoft reference sample. This is **not** a substitute for a qualified legal review: before any organization ships a production deployment built on this codebase, it should have its legal/licensing team independently confirm eligibility under the current Duende Software License Agreement and MediatR's RPL 1.5 + commercial terms, as license terms and thresholds are subject to change by the respective vendors.
