#pragma once
#include <cassert>
#include <cstdarg>
#include <cstring>
#define ASSERT(x) assert(x)
#define MIN(a,b) ((a)<(b)?(a):(b))
#define ARRAY_SIZE(x) (sizeof(x)/sizeof((x)[0]))
inline void Log(const char*,...) {}
