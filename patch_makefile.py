#!/usr/bin/env python3
import re

makefile_in = "pcre2/Makefile.am"
makefile_out = "pcre2/Makefile.am"

with open(makefile_in) as f:
    content = f.read()


added_content = f"""
## ------------ Unity Test Framework Support -------------
# Unity: compile without dependency tracking
unity/unity.o: unity/unity.c
	$(CC) $(AM_CFLAGS) $(CFLAGS) -c -o $@ unity/unity.c

# Pattern rule for test harnesses
tests_%: tests_%.o .libs/libpcre2-8.a unity/unity.o
	$(CC) $(AM_CFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests_$*.o .libs/libpcre2-8.a unity/unity.o

# Build test objects with LINK_SIZE defined
tests_%.o: tests/tests_%.c
	$(CC) $(AM_CFLAGS) $(CFLAGS) -DLINK_SIZE=2 -DPCRE2_CODE_UNIT_WIDTH=8 -I./src -I. -c -o $@ tests/tests_$*.c

# Clean test artifacts
CLEANFILES += tests_*.o tests_* unity/*.o
## ------------ End Unity Test Framework Support -------------
"""

# INSERT after "## -------- Testing ----------" line (your original approach!)
content = re.sub(
    r"(## -------- Testing ----------)", 
    r"\1\n" + added_content, 
    content, 
    flags=re.MULTILINE
)

# Write
with open(makefile_out, "w") as f:
    f.write(content)

print("✓ Patched Makefile.am - inserted after Testing section")