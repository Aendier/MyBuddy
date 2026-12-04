[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)]
    [ValidateSet('Setup', 'Check', 'Preview', 'Send')]
    [string]$Action,

    [string]$Title,
    [string]$MarkdownPath,
    [ValidatePattern('^[A-Za-z0-9_.-]+$')]
    [string]$MentionUserId
)

$ErrorActionPreference = 'Stop'
$storeDirectory = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'MyBuddy'
$storePath = Join-Path $storeDirectory 'buddy-channel.json'
$profileId = 'ding37c967956637d20d:0443673804954535'

function Read-SecretText([Security.SecureString]$Value) {
    $buffer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Value)
    try {
        [Runtime.InteropServices.Marshal]::PtrToStringBSTR($buffer)
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($buffer)
    }
}

if ($Action -eq 'Setup') {
    $webhook = Read-Host 'Paste the Buddy webhook URL from MyBuddyChannel' -AsSecureString
    $url = Read-SecretText $webhook
    $endpointPattern = '\Ahttps://oapi\.dingtalk\.com/robot/send\?access_token=([A-Za-z0-9_-]+)\z'
    if ($url -cnotmatch $endpointPattern) {
        throw 'Use the original DingTalk robot webhook URL from MyBuddyChannel.'
    }
    $token = ConvertTo-SecureString $Matches[1] -AsPlainText -Force
    $url = $null
    $Matches = $null
    $keyword = Read-Host 'Custom keyword (press Enter if the robot uses no keyword)' -AsSecureString
    $record = [ordered]@{ token = ConvertFrom-SecureString $token }
    if ($null -ne $keyword -and $keyword.Length -gt 0) {
        $record.keyword = ConvertFrom-SecureString $keyword
    }
    [void][IO.Directory]::CreateDirectory($storeDirectory)
    $pending = [IO.Path]::Combine($storeDirectory, [IO.Path]::GetRandomFileName())
    try {
        [IO.File]::WriteAllText($pending, ($record | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
        if ([IO.File]::Exists($storePath)) {
            [IO.File]::Replace($pending, $storePath, [NullString]::Value)
        } else {
            [IO.File]::Move($pending, $storePath)
        }
    } finally {
        if ([IO.File]::Exists($pending)) { [IO.File]::Delete($pending) }
    }
    Write-Output 'Buddy webhook saved for this Windows user.'
    return
}

if (-not [IO.File]::Exists($storePath)) {
    throw 'Buddy webhook is missing. Run buddy-channel.ps1 Setup in an interactive Windows PowerShell window.'
}
try {
    $record = [IO.File]::ReadAllText($storePath, [Text.Encoding]::UTF8) | ConvertFrom-Json
    $token = Read-SecretText (ConvertTo-SecureString $record.token)
    $keyword = if ($record.keyword) { Read-SecretText (ConvertTo-SecureString $record.keyword) }
} catch {
    throw 'Unable to read the Buddy webhook for this Windows user. Run buddy-channel.ps1 Setup again.'
}

[void](Get-Command dws -ErrorAction Stop)
if ($Action -eq 'Check') {
    [pscustomobject]@{ credential = 'available'; channel = 'MyBuddyChannel'; keywordConfigured = [bool]$keyword } | ConvertTo-Json -Compress
    return
}

if ([string]::IsNullOrWhiteSpace($Title) -or -not [IO.File]::Exists($MarkdownPath)) {
    throw 'Provide the approved title and the path to the UTF-8 Markdown body.'
}
$body = [IO.File]::ReadAllText([IO.Path]::GetFullPath($MarkdownPath), [Text.Encoding]::UTF8)
if ($null -ne $body) {
    $body = $body.Replace("`r", '')
}
if ([string]::IsNullOrWhiteSpace($body)) {
    throw 'The Markdown body is empty.'
}
if ($MentionUserId -and -not $body.Contains("@$MentionUserId")) {
    $body = "@$MentionUserId " + $body
}
if ($keyword -and -not $body.Contains($keyword)) {
    $body += "`n`n" + $keyword
}
$dwsArguments = @(
    'chat', '+messages-send', '--as', 'webhook', '--webhook-token', $token,
    '--profile', $profileId, '--title', $Title, '--markdown', $body, '--format', 'json'
)
if ($MentionUserId) {
    $dwsArguments += @('--at-user-ids', $MentionUserId)
}
if ($Action -eq 'Preview') {
    $dwsArguments += '--dry-run'
} else {
    $dwsArguments += '--yes'
}

$ErrorActionPreference = 'Continue'
$response = & dws @dwsArguments 2>&1
$dwsExitCode = $LASTEXITCODE
foreach ($line in $response) {
    $safeLine = $line.ToString().Replace($token, '[REDACTED]')
    if ($keyword) {
        $encodedKeyword = $keyword | ConvertTo-Json -Compress
        $encodedKeyword = $encodedKeyword.Substring(1, $encodedKeyword.Length - 2)
        $safeLine = $safeLine.Replace($encodedKeyword, '[REDACTED]').Replace($keyword, '[REDACTED]')
    }
    Write-Output $safeLine
}
if ($dwsExitCode -ne 0) { exit $dwsExitCode }
