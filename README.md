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


make tests_compile
./tests_compile
```