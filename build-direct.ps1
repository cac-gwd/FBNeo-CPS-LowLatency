$ErrorActionPreference='Stop'
$archive='scratch/sodium-1022.tar.gz'
if ((Get-FileHash $archive).Hash -ne '1D99E0AFAF27BCE664249232E9DC628AE6BB7B49F0AB53AD6DB372B028A35D9D'){throw 'archive hash'}
tar -xf $archive -C scratch libsodium-win64/lib/libsodium.a libsodium-win64/include
if ($LASTEXITCODE) {throw 'extract'}
gcc -O2 -static -shared -s '-Wl,--no-insert-timestamp' -o rbcrypto.dll sodium_bridge.c -Iscratch/libsodium-win64/include scratch/libsodium-win64/lib/libsodium.a -ladvapi32 -lbcrypt
if ($LASTEXITCODE) {throw 'link'}
objdump -p rbcrypto.dll|Select-String 'DLL Name'
Get-FileHash rbcrypto.dll|ForEach-Object Hash