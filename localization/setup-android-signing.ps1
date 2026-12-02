# Generate a permanent Android fork signing key on Windows and register it with GitHub.
# Run locally from PowerShell. Requires JDK (keytool) and GitHub CLI (gh).
# The keystore remains on this computer; keep an encrypted offline backup.
$ErrorActionPreference = 'Stop'
$Repo = 'Delliaf/piru'
$Dir = Join-Path $env:USERPROFILE 'Piru-Signing'
$Key = Join-Path $Dir 'piru-release.p12'
if (-not (Get-Command keytool -ErrorAction SilentlyContinue)) { throw 'Install JDK 21 and add its bin directory to PATH.' }
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw 'Install GitHub CLI and run gh auth login.' }
gh auth status
if ($LASTEXITCODE -ne 0) { throw 'Run gh auth login first.' }
New-Item -ItemType Directory -Force -Path $Dir | Out-Null
if (Test-Path $Key) {
    $Prompt = 'Enter the existing keystore password'
} else {
    $Prompt = 'Choose a strong new password for the permanent signing key (at least 12 characters)'
}
$Secure = Read-Host $Prompt -AsSecureString
$Ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($Secure)
try {
    $env:PIRU_LOCAL_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($Ptr)
    if ($env:PIRU_LOCAL_PASSWORD.Length -lt 12) { throw 'Use at least 12 characters.' }
    if (-not (Test-Path $Key)) {
        & keytool -genkeypair -keystore $Key -storetype PKCS12 -alias piru -keyalg RSA -keysize 4096 -validity 10000 -dname 'CN=Piru Russian Edition' -storepass:env PIRU_LOCAL_PASSWORD -keypass:env PIRU_LOCAL_PASSWORD
        if ($LASTEXITCODE -ne 0) { throw 'Key generation failed.' }
    }
    & keytool -list -keystore $Key -storetype PKCS12 -alias piru -storepass:env PIRU_LOCAL_PASSWORD
    if ($LASTEXITCODE -ne 0) { throw 'Invalid key or password.' }
    [Convert]::ToBase64String([IO.File]::ReadAllBytes($Key)) | gh secret set PIRU_KEYSTORE_B64 --repo $Repo
    if ($LASTEXITCODE -ne 0) { throw 'Failed to store keystore secret.' }
    $env:PIRU_LOCAL_PASSWORD | gh secret set PIRU_KEYSTORE_PASSWORD --repo $Repo
    if ($LASTEXITCODE -ne 0) { throw 'Failed to store password secret.' }
    Write-Host "Configured GitHub signing secrets. Back up $Key and its password separately."
    Write-Host 'If the release job already failed, rerun failed jobs from Actions. Do not generate a different key.'
} finally {
    Remove-Item Env:PIRU_LOCAL_PASSWORD -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($Ptr)
}
