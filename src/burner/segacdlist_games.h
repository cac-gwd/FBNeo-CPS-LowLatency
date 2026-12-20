// sega cd / mega-cd game detection via SHA1 of toc (toc-hash, printed in the log as "TOC Hash")
// discs not listed here fall back to the disc header title and a short name made from the file name

struct sega_cd_game {
	TCHAR *sha1;
	TCHAR *name;
	TCHAR *id;
	TCHAR *year;
	TCHAR *company;
	TCHAR *nvram;	// nvram shared by the discs of a multi-disc game (NULL: own nvram)
	TCHAR *region;	// security code region (U, E or J) when discs of several regions share the same toc (NULL: any)
	TCHAR *serial;	// product code of the disc header (sector 0, offset 0x180, trailing spaces removed), printed in the log as "Disc Serial" (NULL / not set: any)
	TCHAR *date;	// copyright / release date field of the disc header (offset 0x110), only when the serial isn't enough (NULL / not set: any)
};

static sega_cd_game segacd_games[] = {
	{},
};
