$ErrorActionPreference = "Stop"

$repositoryUrl = "https://github.com/markhse06/hw6-static-analysis.git"
$projectRoot = $PSScriptRoot

if (-not (Test-Path -LiteralPath (Join-Path $projectRoot "README.md"))) {
    throw "README.md was not found. Run this script from the hw6 project folder."
}

$noreplyEmail = Read-Host "Enter your GitHub no-reply email from Settings > Emails"
if ($noreplyEmail -notmatch '^[^\s@]+@users\.noreply\.github\.com$') {
    throw "Use the GitHub no-reply email ending in @users.noreply.github.com. No files were staged."
}

Push-Location $projectRoot
try {
    if (-not (Test-Path -LiteralPath (Join-Path $projectRoot ".git"))) {
        & git init --initial-branch=main
        if ($LASTEXITCODE -ne 0) { throw "git init failed with exit code $LASTEXITCODE" }
    }

    $currentBranch = (& git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Could not read the current Git branch." }
    if ($currentBranch -ne "main") {
        & git branch -M main
        if ($LASTEXITCODE -ne 0) { throw "Could not set the local branch to main." }
    }

    & git config user.name "markhse06"
    if ($LASTEXITCODE -ne 0) { throw "Could not set the repository-local commit name." }
    & git config user.email $noreplyEmail
    if ($LASTEXITCODE -ne 0) { throw "Could not set the repository-local no-reply email." }

    $remotes = @(& git remote)
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect configured Git remotes." }
    if ($remotes -contains "origin") {
        $existingUrl = (& git remote get-url origin).Trim()
        if ($LASTEXITCODE -ne 0) { throw "Could not read the origin URL." }
        if ($existingUrl -ne $repositoryUrl) {
            throw "origin already points to a different repository: $existingUrl"
        }
    } else {
        & git remote add origin $repositoryUrl
        if ($LASTEXITCODE -ne 0) { throw "Could not add the origin remote." }
    }

    & git add --all
    if ($LASTEXITCODE -ne 0) { throw "Could not stage project files." }

    & git diff --cached --quiet
    if ($LASTEXITCODE -eq 0) { throw "There are no staged changes to publish." }
    if ($LASTEXITCODE -gt 1) { throw "Could not inspect staged changes." }

    Write-Host "Files staged for the public repository:"
    & git status --short
    if ($LASTEXITCODE -ne 0) { throw "Could not show staged files." }

    & git commit -m "Complete homework 6 static analysis and CI"
    if ($LASTEXITCODE -ne 0) { throw "Commit failed with exit code $LASTEXITCODE" }

    & git push --set-upstream origin main
    if ($LASTEXITCODE -ne 0) {
        throw "Push failed. Authenticate with Git locally if prompted, then rerun this script. Do not send passwords or tokens in chat."
    }

    Write-Host "Published successfully: https://github.com/markhse06/hw6-static-analysis"
} finally {
    Pop-Location
}
