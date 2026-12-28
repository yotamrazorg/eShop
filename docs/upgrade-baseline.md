# Upgrade baseline

Recorded before any change, at commit `4d184d0`, on Linux with .NET SDK 10.0.405. Later upgrade steps are compared against this.

## Results

| Check | Result |
| --- | --- |
| Restore (`eShop.Web.slnf`) | Passed, with NuGet audit warnings (see below) |
| Build (`eShop.Web.slnf`) | Passed: 0 errors, 36 warnings, all NuGet audit (`NU19xx`) |
| Format check (`dotnet format --verify-no-changes`) | **Failed**: 135 `WHITESPACE`, 52 `CHARSET`, 27 `IMPORTS`, 2 `FINALNEWLINE` |
| Unit tests | 72 passed, 0 failed, 0 skipped |

| Unit test project | Passed |
| --- | --- |
| `Application.UnitTests` | 13 |
| `Basket.UnitTests` | 8 |
| `Ordering.UnitTests` | 43 |
| `eShop.AppHost.UnitTests` | 8 |

## Not run

These were not executed, so nothing is known about whether they passed at the baseline.

| Check | Reason |
| --- | --- |
| `Basket`, `Catalog`, `Ordering` and `Webhooks` functional tests | Need Docker, which was not available |
| Playwright (`e2e/`) | Needs the running application, which needs Docker; the application was not started |
| MAUI build and `ClientApp.UnitTests` | Need Windows or macOS |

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
