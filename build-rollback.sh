#!/bin/sh
set -eu
make -j4 mingw BUILD_X64_EXE=1 SKIPDEPEND=1 RELEASEBUILD=1
g++ -O2 -static -shared -o queue.dll ggpo/bridge.cpp ggpo/game_input.cpp ggpo/input_queue.cpp
