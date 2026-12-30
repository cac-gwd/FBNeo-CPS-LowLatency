@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PATH=%SystemRoot%\System32;%SystemRoot%"
if exist runtime (
  echo runtime already exists. For a fresh setup use a new folder.
  pause
  exit /b 1
)
if not exist python-3.14.11-amd64.zip (
  echo Place this official ZIP beside Setup-Python.cmd and run again:
  echo https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip
  pause
  exit /b 1
)
echo Setting up Python...
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; function Digest($s){$alg=[Security.Cryptography.SHA256]::Create(); try{return [BitConverter]::ToString($alg.ComputeHash($s)).Replace('-','')} finally{$alg.Dispose()}}; Add-Type -AssemblyName System.IO.Compression; Add-Type -AssemblyName System.IO.Compression.FileSystem;" ^
 "$root=(Get-Location).ProviderPath; $lang=[Globalization.CultureInfo]::CurrentUICulture.Name; try { $lang=[Windows.System.UserProfile.GlobalizationPreferences, Windows.System.UserProfile, ContentType=WindowsRuntime]::Languages[0] } catch {}; if ($lang -match '^ja(-|$)') { $msg=[IO.File]::ReadAllLines([IO.Path]::Combine($root,'setup-status.txt')) } else { $msg=@('Checking the Python archive. Please keep this window open.','Files extracted and verified: ','Python setup finished.') }; [Console]::WriteLine($msg[0]); $file=[IO.File]::OpenRead([IO.Path]::Combine($root,'python-3.14.11-amd64.zip'));" ^
 "try { if ((Digest $file) -ne '3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e') {throw 'Incorrect PSF archive'};" ^
 "$file.Position=0; $zip=[IO.Compression.ZipArchive]::new($file,[IO.Compression.ZipArchiveMode]::Read); $d=[IO.Path]::Combine($root,'setup-'+[guid]::NewGuid().ToString('N')); [void][IO.Directory]::CreateDirectory($d);" ^
 "$lines=[IO.File]::ReadAllLines([IO.Path]::Combine($root,'runtime-files.sha256')); $count=0; $next=100; foreach($line in $lines) { $h,$p=$line -split '  ',2; $e=$zip.GetEntry($p); if(!$e -or $p.Contains('..') -or $p.Contains(':') -or [IO.Path]::IsPathRooted($p)){throw 'Bad manifest'};" ^
 "$target=[IO.Path]::Combine($d,$p); [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)); [IO.Compression.ZipFileExtensions]::ExtractToFile($e,$target); $stream=[IO.File]::OpenRead($target); try{if((Digest $stream) -ne $h){throw 'File mismatch'}}finally{$stream.Dispose()}; $count++; if($count -ge $next -or $count -eq $lines.Length){[Console]::WriteLine($msg[1]+$count+'/'+$lines.Length); $next+=100} };" ^
 "[IO.File]::WriteAllLines([IO.Path]::Combine($d,'python314._pth'),[string[]]@('.','DLLs','Lib','..'),[Text.Encoding]::ASCII); [IO.Directory]::Move($d,[IO.Path]::Combine($root,'runtime')); [Console]::WriteLine($msg[2])" ^
 "} finally {if($zip){$zip.Dispose()}; $file.Dispose()}"
if errorlevel 1 (
  echo Setup failed. Use a new writable NTFS folder and the exact ZIP above.
  pause
  exit /b 1
)
echo Setup complete. Keep runtime private. Start Friend.cmd.
pause
exit /b 0
