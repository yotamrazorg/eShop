# Upgrade baseline

Recorded before any change, at commit `4d184d0`, on Linux with .NET SDK 10.0.405. Later upgrade steps are compared against this.

## Results

| Check | Result |
| --- | --- |
| Restore (`eShop.Web.slnf`) | Passed, with NuGet audit warnings (see below) |
| Build (`eShop.Web.slnf`) | Passed: 0 errors, 36 warnings, all NuGet audit (`NU19xx`) |
| Format check (`dotnet format --verify-no-changes`) | **Failed**: 135 `WHITESPACE`, 52 `CHARSET`, 27 `IMPORTS`, 2 `FINALNEWLINE` |
| Unit tests | 72 passed, 0 failed, 0 skipped |
| Playwright (`e2e/`, 4 tests) | **1 passed, 1 failed, 2 did not run** (see [Playwright](#playwright)) |

| Unit test project | Passed |
| --- | --- |
| `Application.UnitTests` | 13 |
| `Basket.UnitTests` | 8 |
| `Ordering.UnitTests` | 43 |
| `eShop.AppHost.UnitTests` | 8 |

## Playwright

Run on Linux with the services started natively, not through the Aspire AppHost: local PostgreSQL, Redis and RabbitMQ, and `dotnet run` for each web and worker project with the settings `AppHost.cs` would pass. The mobile BFF gateway was not started. These results therefore say nothing about the AppHost orchestration itself. The runs were made after the other baseline checks, each on the commit named in its column.

| Test | Before any change (`4d184d0`) | Both defects fixed, no package changes (`e862d60`) | After the servicing update (`ef9e6d0`) |
| --- | --- | --- | --- |
| Login setup | **Failed** | Passed | Passed |
| Browse catalog and view a product | Passed | Passed | Passed |
| Add, update and remove a cart item | Did not run | Passed | Passed |
| Place an order through checkout | Did not run | Passed | Passed |

No test was skipped. At `4d184d0`, `Identity.API` exited at startup with `ConnectionString is missing. It should be provided in 'ConnectionStrings:identity-store'`, so sign-in failed and the two tests that depend on it did not run.

## Not run

These were not executed, so nothing is known about whether they pass, either at the baseline or after the update.

| Check | Reason | Check before merge |
| --- | --- | --- |
| `Basket`, `Catalog`, `Ordering` and `Webhooks` functional tests | Need Docker, which was not available | `.github/workflows/pr-validation.yml` on the pull request |
| MAUI build and `ClientApp.UnitTests` | Need Windows or macOS | `.github/workflows/pr-validation-maui.yml` on the pull request |

## Vulnerable packages

From `dotnet list package --vulnerable --include-transitive`:

| Package | Version | Severity | Advisory |
| --- | --- | --- | --- |
| `Aspire.Hosting`, `Aspire.Hosting.AppHost` | 13.6.0, 13.6.1 | High | GHSA-f7vh-h5g3-7jrh |
| `MessagePack` | 2.5.302 | Moderate | GHSA-qhrr-8q5h-9q3h |
| `Microsoft.AspNetCore.Identity.EntityFrameworkCore`, `Microsoft.Extensions.Identity.Core` | 10.0.12 | Moderate, High | GHSA-47j5-f64q-w7xc, GHSA-fq9x-gv3c-8fxr |
| `Microsoft.Bcl.Cryptography` | 10.0.2 | High | GHSA-jhxf-6qff-p2jg |
| `Microsoft.Extensions.Validation` | 10.0.12 | High | GHSA-rqwp-67g9-2w53 |
| `YamlDotNet` | 18.1.0 | High | GHSA-r5w3-c3gf-w53h |

## Existing defects

Both were in the code at the baseline. Neither is caused by an upgrade, and each is fixed in its own commit.

1. `Identity.API` read the connection `identity-store`, while the AppHost provides `identitydb`.
2. `PaymentProcessor` serialised `OrderPaymentSucceededIntegrationEvent.OrderId` as `OrderNumber`, while `Ordering.API` expects `OrderId`.

No unit test covered either one.

The Playwright runs show the first one: `Identity.API` did not start before the fix and sign-in passed after it. They do not show the second, because the checkout test does not check the payment status of the order.

## After the .NET servicing update

Recorded on 2026-12-28 on Linux with .NET SDK 10.0.405, after the move to the latest .NET 10 servicing level and the server and test package updates.

| Check | Result |
| --- | --- |
| Restore (`eShop.Web.slnf`) | Passed |
| Build (`eShop.Web.slnf`) | Passed: 0 errors, 16 warnings, all `NU1903` for the Aspire advisory below |
| Format check (`dotnet format --verify-no-changes`) | Passed |
| Unit tests | 73 passed, 0 failed, 0 skipped |
| Playwright (`e2e/`, 4 tests) | 4 passed, run natively as described in [Playwright](#playwright) |

`Application.UnitTests` has one more test than at the baseline (14), for the `OrderId` serialisation defect. The other projects have the same counts.

The `ClientApp.UnitTests` sources have changed (assertions flagged by the newer MSTest analyzers) and have not been compiled. They are outside `eShop.Web.slnf`, so the format check does not cover them.

### Open package findings

| Package | Finding | Why it is open |
| --- | --- | --- |
| `Aspire.Hosting`, `Aspire.Hosting.AppHost` 13.6.x | High, GHSA-f7vh-h5g3-7jrh, fixed in 13.6.5. The advisory concerns the Aspire Dashboard login on macOS | `Aspire.*` packages are upgraded together in the Aspire step |
| `Duende.IdentityServer` 7.3.2 | Deprecated: critical bugs | Upgraded in the IdentityServer step |
| `Microsoft.Testing.Platform` 2.0.2, in the four functional test projects | Deprecated: legacy | Comes from `xunit.v3.mtp-v2` 3.2.2, the latest 3.x release; xUnit stays on 3.x |

## After the MAUI 10 upgrade

Recorded on 2026-12-29 on Linux with .NET SDK 10.0.405, for `ClientApp`, `HybridApp` and `ClientApp.UnitTests`. It replaces the MAUI row under [Not run](#not-run) and the note above that the `ClientApp.UnitTests` sources have not been compiled.

The "before" column is .NET MAUI 9, at commit `8737b78`, built the same way: 9.0.30 in `ClientApp` and `HybridApp`, and 9.0.40 in `ClientApp.UnitTests`.

| Check | Before | After (MAUI 10.0.130) |
| --- | --- | --- |
| Build: `ClientApp` (`net10.0-android`, `net10.0`), `HybridApp` (`net10.0-android`), `ClientApp.UnitTests` | Passed, 0 warnings | Passed, 0 warnings |
| `ClientApp.UnitTests` | 32 passed | 32 passed, 0 failed, 0 skipped |
| Deprecated packages | `IdentityModel` 7.0.0, `IdentityModel.OidcClient` 6.0.0 | None |
| Vulnerable packages | None | None |

`eShop.Web.slnf` still builds: 0 errors, 16 warnings, all `NU1903` for the Aspire advisory, as after the .NET servicing update.

Minimum OS versions are unchanged, and no new package asks for a higher one: iOS and Mac Catalyst 15.0, Windows 10.0.17763, Android 21 for `ClientApp` and 24 for `HybridApp`.

### Not verified

| Check | Reason | Check before merge |
| --- | --- | --- |
| Windows build and tests | No Windows machine | `.github/workflows/pr-validation-maui.yml` on the pull request |
| iOS and Mac Catalyst builds | Need macOS | Build on a Mac |
| Release builds, trimming and AOT | Only Debug was built | Publish each target |
| Running either app: sign-in, catalog, basket, checkout, token refresh and sign-out | No device or emulator | Smoke test on each platform |
| Layout: safe areas, status bar colour, keyboard panning on the sign-in page | No device or emulator | Compare with the MAUI 9 build |

Two layout differences are expected on Android, where MAUI 10 draws edge to edge: the dimmed backdrop of the catalog item page reaches under the status bar, and on Android 15 and later the areas behind `HybridApp`'s system bars show the page background.

### Build prerequisites

- Linux (Android only): the `maui-android` workload, JDK 21 and the Android SDK.
- Windows and macOS: the `maui` workload.

### Sign-in

`Duende.IdentityModel.OidcClient` 7.1.1 sends the client secret in the body of the pushed authorization request, where version 6.0.0 used a `Basic` header. No client or server setting changed.

Found, not changed:

- `ClientApp` asks to return to `maui://authcallback` after sign-out, while `Identity.API` registers `maui://authcallback/Account/Redirecting`, so sign-out may not return to the app.
- `Identity.API` logs that pushed authorization requests need a Duende Business Edition licence or higher. The previous client used them too.

### Follow-up

.NET MAUI 10 is supported until 11 May 2027, so the client apps need another upgrade before then.
