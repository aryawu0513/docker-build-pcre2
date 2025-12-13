## Interactive Bash / Docker Setup

Launch an interactive bash session inside the container:
```bash
./docker-build.sh
podman run -it --rm -v $PWD/pcre2:/pcre2 build-pcre2 /bin/bash
```
redo the things we had in dockefile locally:
```
./autogen.sh
./configure
make
make install
make check

cd /unity
gcc -c -fPIC -o unity.o unity.c -I.
``` 


## How to run a test file:

Patch to Add to Makefile.am
```bash
## ------------ Unity Test Framework Support -------------

# Unity test harness support - similar to zlib pattern
if WITH_PCRE2_8

# Pattern rule for test harnesses
tests_%: tests_%.o .libs/libpcre2-8.a unity/unity.o
	$(CC) $(AM_CFLAGS) $(LDFLAGS) -o $@ tests_$*.o .libs/libpcre2-8.a unity/unity.o

# Build the object for a test harness in tests/
tests_%.o: tests/tests_%.c src/pcre2.h
	$(CC) $(AM_CFLAGS) -DPCRE2_CODE_UNIT_WIDTH=8 -I$(srcdir)/src -I. -c -o $@ tests/tests_$*.c

# Clean test artifacts
clean-unity-tests:
	rm -f tests_*.o tests_* unity/*.o

CLEAN_LOCAL_TARGETS += clean-unity-tests
PHONY_TARGETS += clean-unity-tests

endif # WITH_PCRE2_8

## ------------ End Unity Test Framework Support -------------
```
Add an example in /tests/:

```bash
autoreconf -fi #Regenerate Makefile
./configure
make #or make libpcre2-8.la

make tests_compile
./tests_compile
```

Note that for all test files we call the 8-bit regex engine. i.e. we force:
```
#define PCRE2_CODE_UNIT_WIDTH 8
#include "pcre2.h"
```
PCRE2 ships three libraries: libpcre2-8, libpcre2-16, libpcre2-32
They share nearly the same API. We do PCRE2 8-bit because it is the default and easiest to test.



Feeding entire files like these to an LLM will almost certainly exceed context limits for: 
	•	pcre2_compile.c (11k)
	•	pcre2_match.c (8k)
	•	pcre2_ucd.c (5.8k)
	•	pcre2_dfa_match.c (4k)
For those files, we just feed the content of that funciton, but with the documentaiton and any struct def context added to it.
Then also add the hlper functions.


## MUll:
```bash
make clean
cd unity
gcc -c -fPIC -o unity.o unity.c -I.
cd ..
./autogen.sh
export CC=clang-14
export CFLAGS="-fpass-plugin=/usr/lib/mull-ir-frontend-14 -g -grecord-command-line -fprofile-instr-generate -fcoverage-mapping"
export C_INCLUDE_PATH="/pcre2/src:/pcre2/tests:/pcre2/unity"
./configure
make -j19 # or make libpcre2-8.la
```

example:
```bash
make tests_compile
./tests_compile
mull-runner-14 tests_compile --debug >> mull_tests_compile.out 2>&1

make tests_pcre2_compile_pcre2_code_free
./tests_pcre2_compile_pcre2_code_free
mull-runner-14 tests_pcre2_compile_pcre2_code_free --debug >> mull_tests_pcre2_compile_pcre2_code_free.out 2>&1
```
