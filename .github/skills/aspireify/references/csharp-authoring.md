# C# AppHost Authoring

Patterns for editing C# AppHosts — both project-based (`.csproj` + `AppHost.cs` or
`Program.cs`) and file-based (`apphost.cs` with `#:` directives).

> Look up unfamiliar API: `aspire docs api search <query> --language csharp`
> then `aspire docs api get <id>`. Don't guess overloads.

## Project-based (.csproj)

The AppHost is a `Microsoft.NET.Sdk` project that references the Aspire hosting
packages:

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
  </PropertyGroup>
  <ItemGroup>
    <!-- Omit Version when the repo uses central package management -->
    <PackageReference Include="Aspire.Hosting.AppHost" Version="17.0.2" />
    <PackageReference Include="Aspire.Hosting.Dotnet" Version="17.0.2" />
  </ItemGroup>
</Project>
```

Building or running a C# AppHost needs the Aspire CLI bundle, so install an
Aspire CLI compatible with the package version first.

`AppHost.cs` (or `Program.cs`):

```csharp
var builder = DistributedApplication.CreateBuilder(args);

var pg = builder.AddPostgres("pg").AddDatabase("appdb");
var cache = builder.AddRedis("cache");

var api = builder.AddDotnetProject("api", "../Api/Api.csproj")
    .WithReference(pg)
    .WithReference(cache)
    .WaitFor(pg)
    .WithExternalHttpEndpoints();

builder.AddDotnetProject("worker", "../Worker/Worker.csproj")
    .WithReference(pg)
    .WaitFor(pg);

builder.AddNextJsApp("web", "../web")
    .WithReference(api)
    .WaitFor(api)
    .WithBrowserLogs();

builder.Build().Run();
```

`AddDotnetProject` (package `Aspire.Hosting.Dotnet`) takes a path relative to the
AppHost directory, and the AppHost needs no `ProjectReference` to that project.

Older AppHosts use `<Sdk Name="Aspire.AppHost.Sdk" />` and
`AddProject<Projects.X>`. Both are obsolete in Aspire 17. If a `Microsoft.NET.Sdk`
AppHost still uses `AddProject<Projects.X>`, the `Projects.X` class is generated
only for a `ProjectReference` marked
`IsAspireProjectResource="true" ReferenceOutputAssembly="false"`.

## File-based AppHost (apphost.cs)

Top of file uses `#:package` directives — no `.csproj` required:

```csharp
#:package Aspire.Hosting.AppHost@17.0.2
#:package Aspire.Hosting.Dotnet@17.0.2
#:package Aspire.Hosting.PostgreSQL@17.0.2
#:package Aspire.Hosting.Redis@17.0.2
#:package Aspire.Hosting.JavaScript@17.0.2

var builder = DistributedApplication.CreateBuilder(args);

var pg = builder.AddPostgres("pg").AddDatabase("appdb");
var cache = builder.AddRedis("cache");

var api = builder.AddDotnetProject("api", "../Api/Api.csproj")
    .WithReference(pg)
    .WithReference(cache)
    .WithExternalHttpEndpoints();

builder.AddNextJsApp("web", "../web")
    .WithReference(api)
    .WithBrowserLogs();

builder.Build().Run();
```

Older file-based AppHosts use `#:sdk Aspire.AppHost.Sdk@<version>` instead of the
`Aspire.Hosting.AppHost` package directive.

## Common Builder Methods

| Method | Purpose |
|--------|---------|
| `AddDotnetProject(name, path)` | Add a .NET project or file-based app |
| `AddContainer(name, image)` | Add a container |
| `AddDockerfile(name, contextPath)` | Build from a Dockerfile |
| `AddNodeApp(name, scriptPath)` | Plain Node service |
| `AddNextJsApp(name, projectPath)` | Next.js with auto standalone publish |
| `AddViteApp(name, projectPath)` | Vite app — pair with `PublishAsStaticWebsite` |
| `AddPostgres` / `AddRedis` / `AddMongoDB` / `AddRabbitMQ` / `AddSqlServer` / `AddMySql` / `AddKafka` | Datastores & messaging |
| `AddAzureCosmosDB` / `AddAzureServiceBus` / `AddAzureRedis` / `AddAzureStorage` / `AddAzureSqlServer` | Azure resources |
| `WithReference(other)` | Inject connection string / endpoints |
| `WaitFor(other)` | Block start until target is ready |
| `WithEnvironment("KEY", value)` | Add env var (any value type — endpoint, parameter, expression) |
| `WithExternalHttpEndpoints()` | Mark HTTP endpoints as externally reachable |
| `WithEndpoint(name, e => …)` | Add or **update** existing endpoints |
| `WithHttpHealthCheck(path)` | Wire health check used by `WaitFor` |

## Endpoints

`WithEndpoint` updates the existing endpoint when called twice with the same name
(rather than throwing). Use this to layer endpoint config across helpers.

```csharp
var api = builder.AddDotnetProject("api", "../Api/Api.csproj")
    .WithEndpoint("admin", e => e.Port = 9000)
    .WithEndpoint("admin", e => e.ExcludeReferenceEndpoint = true);
//                                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
// Admin endpoint is NOT injected into consumers via WithReference().
```

## Compute Environments

When multiple environments are declared, every resource **must** explicitly bind
to one with `.WithComputeEnvironment(env)`.

```csharp
var aca = builder.AddAzureContainerAppEnvironment("aca");
var aks = builder.AddAzureKubernetesEnvironment("aks")
    .WithSystemNodePool("Standard_D2s_v5", minCount: 1, maxCount: 3);

builder.AddDotnetProject("api", "../Api/Api.csproj").WithComputeEnvironment(aca);
builder.AddDotnetProject("worker", "../Worker/Worker.csproj").WithComputeEnvironment(aks);
```

Plain Kubernetes (Helm-based): `AddKubernetesEnvironment("k8s")`.

## JavaScript Publish Helpers

| Helper | Use For |
|--------|---------|
| `PublishAsStaticWebsite(apiPath, apiTarget)` | Vite SPA → YARP-served static site, optional API reverse-proxy |
| `PublishAsNodeServer(entryPoint, outputPath)` | Pre-bundled Node server (TanStack Start, SvelteKit) |
| `PublishAsPackageScript(scriptName)` | package-manager `start` / `serve` runtime (full Nitro Next.js, Remix, Astro SSR) |

```csharp
#pragma warning disable ASPIREJAVASCRIPT001
builder.AddViteApp("web", "../web")
    .WithReference(api)
    .PublishAsStaticWebsite(apiPath: "/api", apiTarget: api);
#pragma warning restore ASPIREJAVASCRIPT001
```

`AddNextJsApp` auto-applies standalone publishing — no explicit `PublishAs*`
needed. Set `output: "standalone"` in `next.config.js`.

## Browser Logs

```csharp
builder.AddViteApp("frontend", "../frontend")
    .WithBrowserLogs();   // Aspire.Hosting.Browsers — adds console + screenshots to dashboard
```

## Azure-Specific

| API | Purpose |
|-----|---------|
| `AddAzureFrontDoor("frontdoor").WithOrigin(api).WithOrigin(web)` | Global edge/CDN — provisions endpoint, origin group, origin, route per `WithOrigin` |
| `AddNetworkSecurityPerimeter("nsp").WithAccessRule(...)` + `resource.WithNetworkSecurityPerimeter(nsp)` | NSP for Storage / Key Vault / Cosmos / SQL |
| `AddAzureKubernetesEnvironment("aks").WithSystemNodePool(sku, minCount, maxCount)` | AKS hosting |
| `AddPromptAgent(...)` | Azure AI Foundry Prompt Agent (replaces non-functional `AddAndPublishPromptAgent`) |
| `resource.WithPrivateEndpoint()` | Now supported on ACR, Azure OpenAI, AI Foundry |

## Lifecycle Hooks

```csharp
builder.SubscribeBeforeStart(async e => { /* runs before resources start */ });
builder.SubscribeAfterResourcesCreated(async e => { /* runs after creation */ });
```

## HTTP Commands

```csharp
builder.AddDotnetProject("api", "../Api/Api.csproj")
    .WithHttpCommand("/admin/sync", "Sync now", commandOptions: new()
    {
        ResultMode = HttpCommandResultMode.Auto  // None | Auto | Json | Text
    });
```

`HttpCommandResultMode` returns the response body to the dashboard's
notification center.
