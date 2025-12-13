from test_container_one_mull import run_build_execute_mutate_for_one_pcre_program


default_progs = [
    # Core compilation
    "pcre2_compile",
    "pcre2_compile_cgroup",
    "pcre2_compile_class",
    "pcre2_auto_possess",
    "pcre2_find_bracket",
    
    # Matching
    "pcre2_dfa_match",
    "pcre2_match",
    "pcre2_match_next",
    "pcre2_match_data",
    
    # Analysis & optimization
    "pcre2_study",
    
    # String operations
    "pcre2_substitute",
    "pcre2_substring",
    "pcre2_string_utils",
    
    # Unicode & validation
    "pcre2_valid_utf",
    "pcre2_extuni",
    "pcre2_ord2utf",
    "pcre2_script_run",
    "pcre2_ucd",
    "pcre2_xclass",
    
    # Context & configuration
    "pcre2_context",
    "pcre2_config",
    "pcre2_error",
    
    # Pattern utilities
    "pcre2_newline",
    "pcre2_pattern_info",
    "pcre2_serialize",
    "pcre2_convert",
    
    # Tables & character classes
    "pcre2_tables",
    "pcre2_maketables",
    
    # POSIX wrapper
    "pcre2posix",
]

if __name__ == "__main__":
    success = 0
    failed = 0
    print(len(default_progs), " files to execute tests for.")
    for i, program_name in enumerate(default_progs, 1):
        print(f"\n{'='*70}")
        print(f"Executing tests for pcre2 files: {program_name}")
        print(f"[{i}/{len(default_progs)}] {program_name}")
        print('='*70)
        try:
            run_build_execute_mutate_for_one_pcre_program(program_name, enable_mutation_testing=True)
            success += 1
            print(f"✓ {program_name} DONE")
        except Exception as e:
            failed += 1
            print(f"✗ {program_name} FAILED: {e}")
            continue  # Keep going to next program
    print(f"\n{'='*70}")
    print(f"SUMMARY: {success} success, {failed} failed")
    print('='*70)