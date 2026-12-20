[CmdletBinding()]
param([Parameter(Position=0)][string]$Game, [switch]$Windowed)
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
Set-Location -LiteralPath $root
$cfg=Join-Path $root 'config'
$roms=Join-Path $root 'roms'
$exe=Join-Path $root 'fbneo64.exe'
$profile=Join-Path $cfg 'runahead.ini'
$env:FBNEO_RA_LANG=if([Globalization.CultureInfo]::CurrentUICulture.TwoLetterISOLanguageName -eq 'ja'){'ja'}else{'en'}
function Message($ja,$en){if($env:FBNEO_RA_LANG -eq 'ja'){return $ja};return $en}
try {
 foreach($dir in $roms,$cfg,(Join-Path $cfg 'games')){[void][IO.Directory]::CreateDirectory($dir)}
 if(!(Test-Path -LiteralPath $exe -PathType Leaf)){throw (Message 'fbneo64.exe がありません。ZIP全体を展開してください。' 'Missing fbneo64.exe. Extract the complete ZIP.')}
 $ini=Join-Path $cfg 'fbneo64.ini'
 if(!(Test-Path -LiteralPath $ini)){[IO.File]::Copy((Join-Path $root 'fbneo64.ini'),$ini)}
 $versions=Import-Csv -LiteralPath (Join-Path $root 'ra-versions.csv') -Encoding utf8
 if($Game){
  if($Game -notmatch '^[a-z0-9_-]+$'){throw 'Expected a ROM short name.'}
  & "$root\ra-settings.ps1" -Path $profile -Roms $roms -SyncOnly
 }else{
  $picked=& "$root\ra-settings.ps1" -Path $profile -Roms $roms
  if(!$picked){exit 0}
  if($picked -is [string]){$Game=$picked}
 }
 $argList=@()
 if($Game){
  $entry=$versions|Where-Object Id -eq $Game|Select-Object -First 1
  if(!$entry -and !(Import-Csv -LiteralPath (Join-Path $root 'supported.csv') -Encoding utf8 | Where-Object Id -eq $Game)){throw "Unsupported CPS set: $Game"}
  if($entry){
   $parent=$entry.Parent
   $present=@("$Game.zip","$parent.zip","$Game.7z","$parent.7z")|Where-Object {Test-Path -LiteralPath (Join-Path $roms $_) -PathType Leaf}
   if(!$present){throw (Message "ROMがありません。$roms に $Game.zip と必要な親セット ($parent) を配置してください。" "No ROM found. Place $Game.zip and any required parent set ($parent) in $roms.")}
  }
  $argList+=$Game
 }
 if($Windowed){$argList+='-w'}
 $env:FBNEO_D3D11_SAME_RUN_PRESENT='1'
 $env:FBNEO_D3D11_CPS1_SAME_RUN_PRESENT='1'
 $env:FBNEO_D3D11_CPS3_SAME_RUN_PRESENT='1'
 $env:FBNEO_D3D11_ALLOW_TEARING='0'
 $env:FBNEO_RA_PROFILES='1'
 $env:FBNEO_SF2_TRIAL='1'
 $env:FBNEO_SF3_TRIAL='1'
 $options=@{FilePath=$exe;WorkingDirectory=$root;Wait=$true;PassThru=$true}
 if($argList.Count){$options.ArgumentList=$argList}
 $app=Start-Process @options
 if($app.ExitCode){throw (Message "終了コード $($app.ExitCode)。親ROMとBIOSを確認してください。" "Exit $($app.ExitCode). Check parent ROM and BIOS requirements.")}
 exit 0
}catch{
 [Console]::Error.WriteLine($_.Exception.Message)
 exit 1
}