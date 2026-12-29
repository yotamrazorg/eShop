# Dependency Exceptions

This document catalogues every package version in [`Directory.Packages.props`](../Directory.Packages.props) that is pinned to a prerelease (preview/beta) build because no stable release exists upstream yet. Each entry is a deliberate, time-boxed exception rather than an oversight — it should be re-checked against the linked NuGet feed before each subsequent modernization pass, and the pin should move to the first available stable release.

## Current exceptions (confirmed via NuGet as of 2026-12-29)

| Package | Pinned version | Why | NuGet feed |
|---|---|---|---|
| `Aspire.Hosting.Foundry` | `17.0.2-preview.1.26615.6` | No stable release exists; remains prerelease-only on the 17.0.x Aspire train. Pinned to the latest available preview build. | [nuget.org/packages/Aspire.Hosting.Foundry](https://www.nuget.org/packages/Aspire.Hosting.Foundry) |
| `Aspire.Azure.AI.Extensions.OpenAI` | `17.0.2-preview.1.26615.6` | Same as above. It replaces `Aspire.Azure.AI.OpenAI`, which has no release on the 17.0.x train. | [nuget.org/packages/Aspire.Azure.AI.Extensions.OpenAI](https://www.nuget.org/packages/Aspire.Azure.AI.Extensions.OpenAI) |
| `OpenTelemetry.Instrumentation.GrpcNetClient` | `1.22.0-beta.1` | No stable release exists; this instrumentation package has never shipped past `-beta`/`-rc`. Pinned to the latest available beta build, matching the `1.22.x` line its stable OpenTelemetry siblings (`OpenTelemetry.Extensions.Hosting`, `.Instrumentation.AspNetCore`, `.Instrumentation.Http`, `.Instrumentation.Runtime`) are already on. | [nuget.org/packages/OpenTelemetry.Instrumentation.GrpcNetClient](https://www.nuget.org/packages/OpenTelemetry.Instrumentation.GrpcNetClient) |

## Re-check cadence

Re-check this table whenever `Directory.Packages.props` is next touched for a dependency pass (at minimum, once per modernization milestone). For each row:

1. Query the package's NuGet `v3-flatcontainer` index for a version without a `-preview`/`-beta`/`-rc` suffix.
2. If a stable release now exists, bump the pin to it, remove the corresponding inline `DEPENDENCY EXCEPTION` comment in `Directory.Packages.props`, and remove the row from this table.
3. If no stable release exists yet, bump the pin to the latest available prerelease build, rebuild and retest the solution, and update the version number in both the inline comment and this table.

## History

- **2026-10-13**: All four packages re-pinned from their prior prerelease builds (`Aspire.*` at `13.6.0-preview.1.26479.8`, `OpenTelemetry.Instrumentation.GrpcNetClient` at `1.15.0-beta.1`) to the latest available prerelease build at the time. No stable release existed for any of the four.
- **2026-12-28**: `OpenTelemetry.Instrumentation.GrpcNetClient` moved from `1.19.1-beta.1` to `1.22.0-beta.1` with the rest of OpenTelemetry. Still no stable release. The `Aspire.*` rows were not re-checked; they move with the Aspire upgrade.
- **2026-12-29**: Aspire upgrade to 17.0.2. `Aspire.Hosting.Dotnet` is now stable (`17.0.2`), so its row was removed. `Aspire.Azure.AI.OpenAI` was replaced by `Aspire.Azure.AI.Extensions.OpenAI`, and `Aspire.Hosting.Foundry` moved to the 17.0.2 preview. No stable release exists yet for the three packages above.
