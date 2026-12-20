# Third-party notices / 第三者表示

FBNeo CPS Low Latency for Windows is an independent, non-commercial modification. No official affiliation. Preserve src/license.txt (license.txt in the player package) verbatim, the legacy MAME text, all component notices and corresponding source. This list supplements individual file headers. The licenses/ directory accompanies this document. No single license is asserted over all dependencies.

- Team FB Neo, Dave (Final Burn), Nicola Salmoria, MAME team and contributors. See license.txt and MAME-legacy.txt. Preserve source and binary notices and disclaimers. Non-commercial, no fundraising, public modifications and full source requirements apply.
- LZMA/7z SDK by Igor Pavlov (public domain); libchdr by Romain Tisserand; zlib by Jean-loup Gailly and Mark Adler; miniz, kuba zip, Zstandard, libspng and libpng contributors, Lua, dr_libs, stb_vorbis and r8brain. Notices are included for the respective components.
- This version changes the launcher, settings, run-ahead, validation and state restoration, and adjusts optional drivers, scalers, resource selection and MinGW build compatibility. See CHANGELOG.md and the source history for details. See the original file headers for credits, license choices and notices.

- This non-commercial derivative covers CPS only. Original FBNeo notices list other upstream systems too. Keep src/license.txt unchanged. Source includes all selected Windows build inputs. No game data or BIOS supplied.
- Musashi 3.32 by Karl Stenerud, Z80 and SH-2 by Juergen Buchmueller and contributors. Credits in licenses/core-credits.txt and the executable. PIC16C5x by Tony La Porta (BSD-3-Clause). QSound by Ian Karlsson with thanks to Valley Bell. Yamaha FM by Tatsuyuki Satoh, Jarek Burczynski and contributors.
- Scale2x and Scale3x by Andrea Mazzoleni under their non-commercial alternative terms. Keep corresponding source together with the binary and permit derivatives.
- PlutoSVG and PlutoVG by Samuel Ugochukwu. Portions of this software are copyright © 2000–2014 The FreeType Project (www.freetype.org). All rights reserved. See plutosvg-FTL.TXT and plutosvg-components.txt. See libraries.txt for Lua BitOp, MiniZip and librashader headers. No external shader DLL bundled.
- MinGW-w64, GCC runtime exception and Windows system APIs. See licenses/ and original source headers. No DirectX SDK archive or header pack supplied.
- 原版の著作権表示は全文を保持しています。上流の全システムがこの版で使えるわけではありません。非営利限定で、改変を公開し、再配布時は対応ソース・表示・免責を保持してください。

## Provenance / 出典

The CPS QSound HLE code was contributed by Ian Karlsson to [FBNeo](https://github.com/finalburnneo/FBNeo/commit/ecc9076f61). The six coefficient tables correspond to [ValleyBell and Ian Karlsson's implementation](https://github.com/ValleyBell/qsound-hle/tree/68e63be325ddce6288adc3f571a4647f634046fb). Copyright (c) 2018, ValleyBell, Ian Karlsson. See licenses/QSound-BSD-3-Clause.txt. This fork restores gain after loading a state and adds diagnostics. It does not include the manufacturer's DSP ROM.

The unchanged [FBNeo UI resources](https://github.com/finalburnneo/FBNeo/tree/ee9f71ba88c8597d7defd566babc321761bba740/src/burner/resource) are distributed with this derivative under the FBNeo terms for original material (Team FB Neo, including contributions from JacKc, MCa, dink, taoenwen and tmaul). The upstream marks identify the underlying emulator. This build is independent.

QSoundの係数表は上記実装に対応し、BSD 3条項の原文を同梱しています。メーカーのDSP ROMは含みません。画面素材は上流の原版を保持し、FBNeoの許諾に基づき改変版の一部として使用しています。
