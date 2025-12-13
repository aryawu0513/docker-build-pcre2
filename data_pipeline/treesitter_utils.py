from pathlib import Path
import re
from tree_sitter import Language, Parser, Query, QueryCursor
import tree_sitter_c as tsc

CLANG=Language(tsc.language())
CPARSER=Parser(CLANG)

FUNC_DECL="""
(
  (function_definition
    declarator: (
      function_declarator
        declarator: (identifier) @function.name
        (#eq? @function.name "{name}")
    )
    body: (compound_statement) @function.body
  ) @function.decl
)
"""
FUNC_CALL="""
(call_expression (identifier) @func.name) @call
"""

def get_function_decl(function_name: str, file_path_or_text: Path | str) -> str:
    """
    Find a function with the given name
    """
    if isinstance(file_path_or_text, Path):
        text = file_path_or_text.read_bytes()
    else:
        text = file_path_or_text
    tree = CPARSER.parse(text)
    query = Query(CLANG, FUNC_DECL.format(name = function_name))
    captures = QueryCursor(query).captures(tree.root_node)["function.decl"]
    if len(captures) < 1:
        raise ValueError(f"Function {function_name} not found")
    elif len(captures) > 1:
        print(f"Warning: Found {len(captures)} definitions of {function_name}, using first one")
    
    banner = add_banner_context(text.decode(), captures[0].start_byte)
    return banner + captures[0].text.decode()
    return captures[0].text.decode()

def get_function_helper_names(function_body: str) -> list[str]:
    tree = CPARSER.parse(function_body.encode())
    query = Query(CLANG, FUNC_CALL)
    captures = QueryCursor(query).captures(tree.root_node)
    if not captures:
        return []
    calls = []
    for c in captures["func.name"]:
        calls.append(c.text.decode())
    return calls

def get_function_helpers(function_body: str, file_path: Path) -> list[str]:
    helper_names = get_function_helper_names(function_body)
    helpers = []
    for name in helper_names:
        try:
            found = get_function_decl(name, file_path)
        except:
            # not trying very hard to fetch helpers from any other files for now
            continue 
        if found:
            helpers.append(found)
    return helpers

def extract_file_preamble(file_path: Path) -> str:
    """
    Extract from top of file to (and including) '#include "pcre2_internal.h"'
    plus one blank line after it.
    """
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    preamble_lines = []
    
    for i, line in enumerate(lines):
        preamble_lines.append(line)
        
        # Found the target include line
        if '#include "pcre2_internal.h"' in line:
            # Add one more line if it's blank
            if i + 1 < len(lines) and lines[i + 1].strip() == '':
                preamble_lines.append(lines[i + 1])
            break
    
    return ''.join(preamble_lines)

def add_banner_context(original_code, func_start_byte):
    """
    Find the last /**** … ****/ block preceding a function.
    Returns the banner + everything from banner to function start.
    """
    banner_pattern = re.compile(r'/\*{49}[\s\S]*?\*/', re.MULTILINE)
    
    # Search all banners in the file
    all_banners = list(banner_pattern.finditer(original_code))
    
    # Find the last one that ends before the function starts
    preceding_banner = None
    for b in all_banners:
        if b.end() <= func_start_byte:
            preceding_banner = b
        else:
            break
    
    if preceding_banner:
        before_banner = original_code[:preceding_banner.start()].strip()
        if before_banner == '':
            # Banner is at the very top - skip it (already in preamble)
            print("Banner is at top of file, skipping (already in preamble)")
            return ''
        # Return text from start of banner to start of function
        return original_code[preceding_banner.start():func_start_byte]
    else:
        # No banner found, just return empty string
        print("NO banner found before function.")
        return ''


def construct_function_context(function_name: str, file_path: Path) -> str:
    extracted_preamble = extract_file_preamble(file_path)
    decl = get_function_decl(function_name, file_path)
    helpers = get_function_helpers(decl, file_path)
    constructed_context = "\n\n".join([extracted_preamble, decl] + helpers)
    return constructed_context

if __name__ == "__main__":
    module_name = "pcre2"
    data_pipeline_dir = Path(__file__).parent
    pcre_dir = data_pipeline_dir.parent / module_name
    source_file_path = pcre_dir / "src" / "pcre2_match_next.c"
    function_name = "pcre2_next_match"
    constructed_context = construct_function_context(function_name, source_file_path)
    
    output_file_path = "pcre2_match_next_constructed.c"
    with open(output_file_path, 'w') as f:
        f.write(constructed_context)
    print(f"Modified code with necessary context only written to {output_file_path}")