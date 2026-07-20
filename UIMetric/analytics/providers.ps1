param(
    [Parameter(Mandatory)]
    [ValidateSet('posthog')]
    [string]$Provider,
    [ValidateSet('up', 'stop', 'ps', 'logs')]
    [string]$Action = 'up'
)

$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')

function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command failed with exit code $LASTEXITCODE" }
}

function New-Secret {
    [Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(24)).ToLowerInvariant()
}

$folder = 'analytics/posthog'
$upstream = "$folder/upstream"
$local = "$folder/local"
$envFile = "$local/.env"
if ($Action -eq 'up') {
    New-Item -ItemType Directory -Force $local | Out-Null
    if (-not (Test-Path "$upstream/.git")) {
        Invoke-Checked git @('-c', 'core.autocrlf=false', 'clone', '--depth', '1', '--filter=blob:none', '--sparse', 'https://github.com/PostHog/posthog.git', $upstream)
    }
}

$base = "$upstream/uimetric.hobby.yml"
if ($Action -eq 'up') {
    $revision = '91bf421c3992a75773e7b2a5194978f76b57fa22'
    Invoke-Checked git @('-C', $upstream, 'sparse-checkout', 'set', 'docker', 'posthog/idl', 'posthog/user_scripts')
    $head = git -C $upstream rev-parse HEAD
    if ($head -ne $revision) {
        Invoke-Checked git @('-C', $upstream, 'fetch', '--depth', '1', 'origin', $revision)
        Invoke-Checked git @('-C', $upstream, 'checkout', '--detach', $revision)
    }
    New-Item -ItemType Directory -Force "$upstream/products" | Out-Null
    $routing = Invoke-Checked git @('-C', $upstream, 'show', 'HEAD:products/db_routing.yaml')
    Set-Content "$upstream/products/db_routing.yaml" (($routing -join "`n") + "`n") -NoNewline
    $shellFiles = Get-ChildItem "$upstream/docker/postgres-init-scripts" -File -Filter '*.sh'
    foreach ($file in @($shellFiles.FullName) + "$upstream/docker/kafka/topics.txt") {
        $content = (Get-Content -Raw $file).Replace("`r`n", "`n")
        Set-Content -LiteralPath $file -Value $content -NoNewline
    }
    $yaml = Get-Content -Raw "$upstream/docker-compose.hobby.yml"
    $yaml.Replace('./posthog/posthog/', './posthog/').Replace('./posthog/docker/', './docker/').Replace('./posthog/rust', './rust').Replace('https://$DOMAIN', 'http://$DOMAIN').Replace('https://${DOMAIN}', 'http://${DOMAIN}') | Set-Content $base -NoNewline
    if (-not (Test-Path $envFile)) {
        $keys = @(
            'POSTHOG_SECRET', 'BROWSERLESS_SECRET', 'INTERNAL_REQUEST_TOKEN', 'RECORDING_API_JWT_SECRET',
            'OBJECT_STORAGE_ACCESS_KEY_ID', 'OBJECT_STORAGE_SECRET_ACCESS_KEY',
            'OBJECT_STORAGE_REPLAY_ACCESS_KEY_ID', 'OBJECT_STORAGE_REPLAY_SECRET_ACCESS_KEY',
            'OBJECT_STORAGE_CYMBAL_ACCESS_KEY_ID', 'OBJECT_STORAGE_CYMBAL_SECRET_ACCESS_KEY'
        )
        $settings = @($keys | ForEach-Object { "$_=$(New-Secret)" })
        foreach ($key in @('ENCRYPTION_SALT_KEYS', 'CDP_SEALED_STATE_KEYS')) {
            $settings += "$key=$([Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(24)))"
        }
        $settings += 'DOMAIN=localhost:3031', 'CADDY_HOST=http://', 'REGISTRY_URL=posthog/posthog',
            'POSTHOG_APP_TAG=latest', 'TLS_BLOCK=', 'OPT_OUT_CAPTURE=true', 'GRANIAN_WORKERS=1',
            'SEAWEEDFS_DOCKER_NAME=uimetric-posthog-objectstorage'
        Set-Content $envFile $settings
    }

    New-Item -ItemType Directory -Force "$upstream/share" | Out-Null
    $target = Join-Path (Resolve-Path "$upstream/share") 'GeoLite2-City.mmdb'
    if (-not (Test-Path -LiteralPath $target)) {
        $compressed = "$local/GeoLite2-City.mmdb.br"
        Invoke-Checked curl.exe @('-fLsS', '--retry', '3', 'https://mmdbcdn.posthog.net/', '-o', $compressed)
        $inputStream = [IO.File]::OpenRead((Resolve-Path $compressed))
        $outputStream = [IO.File]::Create("$target.partial")
        $decoder = [IO.Compression.BrotliStream]::new($inputStream, [IO.Compression.CompressionMode]::Decompress)
        try { $decoder.CopyTo($outputStream) } finally { $decoder.Dispose(); $outputStream.Dispose() }
        Move-Item -LiteralPath "$target.partial" -Destination $target
        Remove-Item -LiteralPath $compressed
    }
}

$compose = @('compose', '-p', 'uimetric-posthog', '--env-file', $envFile, '-f', $base, '-f', "$folder/compose.local.yaml")

switch ($Action) {
    'up' {
        Invoke-Checked docker ($compose + @('up', '-d', '--no-build'))
    }
    'logs' { Invoke-Checked docker ($compose + @('logs', '--tail', '30')) }
    default { Invoke-Checked docker ($compose + @($Action)) }
}
