# Detection — Recognizing Aspire Projects

> **Purpose**: How to identify that a project uses Aspire, and which project is the AppHost.

## Detection Signals

### 1. C# AppHost (Definitive — Strongest Signal)

Look for a `.csproj` that references the `Aspire.Hosting.AppHost` package (the Aspire 17 shape):

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
  </PropertyGroup>
  <ItemGroup>
    <!-- With central package management the version is in Directory.Packages.props -->
    <PackageReference Include="Aspire.Hosting.AppHost" />
  </ItemGroup>
</Project>
```

Older AppHosts use the `Aspire.AppHost.Sdk` MSBuild SDK instead, either as
`<Sdk Name="Aspire.AppHost.Sdk" ... />` or `<Project Sdk="Aspire.AppHost.Sdk/...">`.
Aspire 17 marks that SDK obsolete (`ASPIRE012`) but such projects are still AppHosts,
so recognize **both** shapes.

Integration test projects can also reference `Aspire.Hosting.AppHost` to build their own
AppHost in-process. Skip projects that reference a test framework.

**Detection method**: Search `.csproj` files for either shape, then drop test projects:

```bash
grep -rlE 'Include="Aspire\.Hosting\.AppHost"|Aspire\.AppHost\.Sdk' --include="*.csproj" . \
  | while IFS= read -r proj; do
      grep -qiE 'Include="(xunit|MSTest|NUnit|TUnit|Microsoft\.NET\.Test\.Sdk|Aspire\.Hosting\.Testing)|MSTest\.Sdk' "$proj" || echo "$proj"
    done
```

This is the **definitive signal** — a project listed by this command is an Aspire AppHost. All Aspire CLI commands should target that project.

### 1b. File-Based C# AppHost (Definitive)

Single-file C# AppHosts use `apphost.cs` (or similar `.cs` files) with `#:` directives instead of a `.csproj`:

```cs
#:package Aspire.Hosting.AppHost@17.0.2
#:package Aspire.Hosting.Dotnet@17.0.2

var builder = DistributedApplication.CreateBuilder(args);
// ...
builder.Build().Run();
```

Older file-based AppHosts use `#:sdk Aspire.AppHost.Sdk@<version>` instead.

**Detection method**: Search `.cs` files for either directive:

```bash
grep -rlE '#:(package +Aspire\.Hosting\.AppHost|sdk +Aspire\.AppHost\.Sdk)(@|[[:space:]]|$)' --include="*.cs" .
```

File-based AppHosts are run the same way: `aspire start` (never `dotnet apphost.cs` directly).

### 2. TypeScript AppHost (Definitive)

Look for an `apphost.mts` file in the project (older projects use `apphost.ts`):

```bash
find . \( -name "apphost.mts" -o -name "apphost.ts" \) -not -path "*/node_modules/*"
```

A TypeScript AppHost defines resources programmatically in TypeScript instead of C#, using
the SDK that the Aspire CLI generates (`./.aspire/modules/aspire.mjs`; older `apphost.ts`
projects use `./.modules/`).

### 3. `.aspire/modules/` Directory (High Confidence)

Aspire generates a `.aspire/modules/` directory for TypeScript AppHost support files. Its presence strongly indicates an Aspire project:

```bash
[ -d ".aspire/modules" ] && echo "Aspire project detected"
```

### 4. `aspire.config.json` Configuration (High Confidence)

Aspire 13.2+ uses a rooted `aspire.config.json` file (replaces legacy `aspire.json`):

```bash
[ -f "aspire.config.json" ] && echo "Aspire configuration found"
# Legacy fallback:
[ -f "aspire.json" ] && echo "Legacy Aspire config found (pre-13.2)"
```

### 5. `.aspire/` Directory (High Confidence)

The `.aspire/` directory stores Aspire settings and secrets:

```bash
[ -d ".aspire" ] && echo "Aspire settings directory found"
```

### 6. Service Defaults References (Medium Confidence)

Projects that reference `Aspire.ServiceDefaults` are Aspire service projects (not the AppHost, but part of an Aspire solution):

```bash
grep -rl "Aspire.ServiceDefaults" --include="*.csproj" .
```

This indicates the project is **part of** an Aspire solution, but these are the service projects, not the AppHost. Look for the AppHost itself (signals 1, 1b, 2) separately.

---

## Detection Priority

When scanning a repository, check signals in this order:

| Priority | Signal | What It Means |
|----------|--------|---------------|
| 0 | `appHost.path` in `aspire.config.json` | The configured AppHost — target for `aspire start` |
| 1 | `Aspire.Hosting.AppHost` reference (or `Aspire.AppHost.Sdk`) in a non-test `.csproj` | This IS the AppHost — target for `aspire start` |
| 1b | `apphost.cs`, or `#:package Aspire.Hosting.AppHost` / `#:sdk Aspire.AppHost.Sdk` in `.cs` | File-based C# AppHost — target for `aspire start` |
| 2 | `apphost.mts` (or `apphost.ts`) file | TypeScript AppHost — target for `aspire start` |
| 3 | `.aspire/modules/` directory | Aspire project — look for the AppHost |
| 4 | `aspire.config.json` or `.aspire/` | Aspire project — look for the AppHost |
| 5 | `Aspire.ServiceDefaults` references | Part of Aspire solution — AppHost is elsewhere |

## Finding the AppHost Directory

The Aspire CLI commands must be run from the correct context. After detecting an Aspire project:

If `aspire.config.json` has `appHost.path`, use it (the path is relative to that file).
`aspire ls --format Json` also lists candidate AppHosts (.NET AppHosts need the .NET SDK to
be found). To search by hand:

```bash
# C# project AppHost (current or older shape), test projects skipped
APPHOST_PROJECT=$(grep -rlE 'Include="Aspire\.Hosting\.AppHost"|Aspire\.AppHost\.Sdk' --include="*.csproj" . \
  | while IFS= read -r proj; do
      grep -qiE 'Include="(xunit|MSTest|NUnit|TUnit|Microsoft\.NET\.Test\.Sdk|Aspire\.Hosting\.Testing)|MSTest\.Sdk' "$proj" || echo "$proj"
    done | head -n 1)
[ -n "$APPHOST_PROJECT" ] && APPHOST_DIR=$(dirname "$APPHOST_PROJECT")

# Or for file-based C# AppHost
APPHOST_FILE=$(grep -rlE '#:(package +Aspire\.Hosting\.AppHost|sdk +Aspire\.AppHost\.Sdk)(@|[[:space:]]|$)' --include="*.cs" . | head -n 1)

# Or for TypeScript
APPHOST_FILE=$(find . \( -name "apphost.mts" -o -name "apphost.ts" \) -not -path "*/node_modules/*" | head -n 1)
[ -n "$APPHOST_FILE" ] && APPHOST_DIR=$(dirname "$APPHOST_FILE")
```

## Common Project Structures

### Typical C# Aspire Solution

```
MyApp/
├── MyApp.AppHost/              ← AppHost (references Aspire.Hosting.AppHost)
│   ├── MyApp.AppHost.csproj
│   └── Program.cs
├── MyApp.ApiService/           ← Service project
│   └── MyApp.ApiService.csproj
├── MyApp.Web/                  ← Frontend project
│   └── MyApp.Web.csproj
├── MyApp.ServiceDefaults/      ← Shared defaults
│   └── MyApp.ServiceDefaults.csproj
├── .aspire/
│   └── modules/                ← Aspire-generated
├── aspire.config.json
└── MyApp.sln
```

### Typical TypeScript Aspire Project

```
MyApp/
├── apphost.mts                 ← TypeScript AppHost (older: apphost.ts)
├── package.json
├── src/
│   ├── api/                    ← Service project
│   └── web/                    ← Frontend project
├── .aspire/
│   └── modules/
└── aspire.config.json
```

## Non-Aspire Projects

If none of the detection signals are found, this is **not** an Aspire project. Do not apply Aspire-specific rules. Standard .NET commands (`dotnet run`, `dotnet build`) are appropriate for non-Aspire projects.
