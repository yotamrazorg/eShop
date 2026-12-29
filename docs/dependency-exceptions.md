# Dependency Exceptions

This document catalogues every package version in [`Directory.Packages.props`](../Directory.Packages.props) that is pinned to a prerelease (preview/beta) build because no stable release exists upstream yet. Each entry is a deliberate, time-boxed exception rather than an oversight — it should be re-checked against the linked NuGet feed before each subsequent modernization pass, and the pin should move to the first available stable release.

## Current exceptions (confirmed via NuGet as of 2026-10-13 for the `Aspire.*` rows and 2026-12-28 for OpenTelemetry)

| Package | Pinned version | Why | NuGet feed |
|---|---|---|---|
| `Aspire.Hosting.Dotnet` | `13.6.1-preview.1.26506.6` | No stable release exists; remains prerelease-only on the 13.6.x Aspire train. Pinned to the latest available preview build. | [nuget.org/packages/Aspire.Hosting.Dotnet](https://www.nuget.org/packages/Aspire.Hosting.Dotnet) |
| `Aspire.Hosting.Foundry` | `13.6.1-preview.1.26506.6` | Same as above. | [nuget.org/packages/Aspire.Hosting.Foundry](https://www.nuget.org/packages/Aspire.Hosting.Foundry) |
| `Aspire.Azure.AI.OpenAI` | `13.6.1-preview.1.26506.6` | Same as above. | [nuget.org/packages/Aspire.Azure.AI.OpenAI](https://www.nuget.org/packages/Aspire.Azure.AI.OpenAI) |
| `OpenTelemetry.Instrumentation.GrpcNetClient` | `1.22.0-beta.1` | No stable release exists; this instrumentation package has never shipped past `-beta`/`-rc`. Pinned to the latest available beta build, matching the `1.22.x` line its stable OpenTelemetry siblings (`OpenTelemetry.Extensions.Hosting`, `.Instrumentation.AspNetCore`, `.Instrumentation.Http`, `.Instrumentation.Runtime`) are already on. | [nuget.org/packages/OpenTelemetry.Instrumentation.GrpcNetClient](https://www.nuget.org/packages/OpenTelemetry.Instrumentation.GrpcNetClient) |

## Re-check cadence

Re-check this table whenever `Directory.Packages.props` is next touched for a dependency pass (at minimum, once per modernization milestone). For each row:

1. Query the package's NuGet `v3-flatcontainer` index for a version without a `-preview`/`-beta`/`-rc` suffix.
2. If a stable release now exists, bump the pin to it, remove the corresponding inline `DEPENDENCY EXCEPTION` comment in `Directory.Packages.props`, and remove the row from this table.
3. If no stable release exists yet, bump the pin to the latest available prerelease build, rebuild and retest the solution, and update the version number in both the inline comment and this table.

## Client app packages held behind the latest major

`ClientApp`, `HybridApp` and `ClientApp.UnitTests` set their own versions. Each is on the latest release of the line that supports .NET 10: major 16 for `CommunityToolkit.Maui` and major 10 for the others (confirmed via NuGet as of 2026-12-29). Revisit them when the client apps move to .NET 11; .NET MAUI 10 support ends on 11 May 2027.

| Package | Version | Latest | Why |
|---|---|---|---|
| `Microsoft.Maui.Controls`, `Microsoft.Maui.Controls.Maps`, `Microsoft.AspNetCore.Components.WebView.Maui` | `10.0.130` | `11.0.20` | .NET MAUI 11 targets only .NET 11. |
| `CommunityToolkit.Maui` | `16.0.0` | `18.0.0` | Versions 17 and later target only .NET 11. |
| `Microsoft.Extensions.Http`, `Microsoft.Extensions.Logging.Debug` | `10.0.16` | `11.0.1` | Kept on the .NET 10 servicing level. |

## History

- **2026-10-13**: All four packages re-pinned from their prior prerelease builds (`Aspire.*` at `13.6.0-preview.1.26479.8`, `OpenTelemetry.Instrumentation.GrpcNetClient` at `1.15.0-beta.1`) to the latest available prerelease build at the time. No stable release existed for any of the four.
- **2026-12-28**: `OpenTelemetry.Instrumentation.GrpcNetClient` moved from `1.19.1-beta.1` to `1.22.0-beta.1` with the rest of OpenTelemetry. Still no stable release. The `Aspire.*` rows were not re-checked; they move with the Aspire upgrade.
