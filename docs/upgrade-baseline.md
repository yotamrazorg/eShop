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

## After the Aspire and IdentityServer upgrade

Recorded on 2026-12-29 on Linux with .NET SDK 10.0.405, after the move to Aspire 17.0.2 and Duende IdentityServer 7.4.15. Docker was not available.

| Check | Result |
| --- | --- |
| Restore (`eShop.Web.slnf`) | Passed |
| Build (`eShop.Web.slnf`) | Passed: 0 errors, 0 warnings |
| Format check (`dotnet format --verify-no-changes`) | Passed |
| Unit tests | 73 passed, 0 failed, 0 skipped, with the same count per project as above |
| `aspire publish` | Passed: the same set of Azure Container Apps files as with 13.6. The differences are the `rabbitmq:4.4` and `redis:8.10` image tags and a new `AZURE_CONTAINER_APPS_ENVIRONMENT_LOCATION` output |
| Vulnerable packages | None reported |

The only deprecation reported is `Microsoft.Testing.Platform` 2.0.2 and its companion packages (legacy), in the four functional test projects, for the reason given above.

Aspire 17 moves two default container images. The licences below are from the `LICENSE` files of the upstream source branches, not from the images themselves. PostgreSQL stays on the `ankane/pgvector:latest` image the AppHost names.

| Image | Before | After | Licence |
| --- | --- | --- | --- |
| RabbitMQ | `rabbitmq:4.3` | `rabbitmq:4.4` | [MPL 2.0](https://github.com/rabbitmq/rabbitmq-server/blob/v4.4.x/LICENSE), with some files under Apache 2.0 |
| Redis | `redis:8.6` | `redis:8.10` | [Your choice of RSALv2, SSPLv1 or AGPLv3](https://github.com/redis/redis/blob/8.10/LICENSE.txt), as for 8.6 |

Not run, so nothing is known about whether they pass after this upgrade. The Docker-dependent checks were left out of this step by decision.

| Check | Reason | Check before merge |
| --- | --- | --- |
| `Basket`, `Catalog`, `Ordering` and `Webhooks` functional tests | Need Docker | Expected to run from `.github/workflows/pr-validation.yml` on the pull request |
| `aspire start` with every resource healthy, and Playwright against the AppHost | Need Docker | Manually, on a machine with Docker. `.github/workflows/playwright.yml` only runs for pull requests into `main` |
| Sign-in and sign-out in the web app and the webhooks client, token acceptance by the APIs, webhook delivery, dashboard traces and health | Need the running application | Manually, on a machine with Docker |
| Start against PostgreSQL and RabbitMQ containers created before the upgrade | Need Docker | Manually, on a machine with Docker |
| Catalog semantic search and web app chat against Azure AI Foundry | No Foundry deployment was available | Manually, with a Foundry deployment |
| CI pipeline changes (Aspire CLI installation) | Run only in CI | The workflow runs on the pull request |
| MAUI build and `ClientApp.UnitTests` | Need Windows or macOS | `.github/workflows/pr-validation-maui.yml` |

### .NET 11 packages in WebApp and Catalog.API

This departs from the upgrade's targets (.NET 10.0.16 `Microsoft.Extensions.*` packages, with .NET 11 out of scope). `WebApp` and `Catalog.API`, both deployed services, and the test projects that reference them (`Application.UnitTests`, `Catalog.FunctionalTests`) still target `net10.0` but now restore these at 11.0.0:

- `Microsoft.Extensions.AI`, `Microsoft.Extensions.AI.Abstractions` and `Microsoft.Extensions.AI.OpenAI`
- `Microsoft.Extensions.Caching.Abstractions`, `Microsoft.Extensions.DependencyInjection.Abstractions`, `Microsoft.Extensions.Logging.Abstractions` and `Microsoft.Extensions.Primitives`
- `System.Numerics.Tensors`

The cause is `CommunityToolkit.Aspire.OllamaSharp` 17.0.0, which depends on `Microsoft.Extensions.AI` 11.0.0. To allow it, `Directory.Packages.props` skips the 10.0.16 `Logging.Abstractions` pin for those four projects (`UsesExtensionsAI11`) and pins `Microsoft.Extensions.AI.OpenAI` to 11.0.0. The services were not started after this upgrade, so only the build and unit tests cover the combination.

It goes away with a CommunityToolkit 17.x client that depends on `Microsoft.Extensions.AI` 10.x, with removal of the Ollama client integration from the two services, or with a move to .NET 11. Returning to the 13.1.1 client used before would also avoid it, but that has not been tried with Aspire 17. Then remove both overrides.

Separately, `System.Diagnostics.DiagnosticSource` 11.0.0 resolves in most projects. `OpenTelemetry.Api` 1.22.0 requires it, and that predates this upgrade.
