import dspy
import os
from tree_sitter import Language, Parser
import tree_sitter_c as tsc
import re
from pathlib import Path
import json
from treesitter_utils import construct_function_context

def create_global_wrapper_functions(original_code, function_signature, parser):
    """
    Safely create a global wrapper for a 'static' function using tree-sitter.
    If the function is not static or parsing fails, returns the original code unchanged.
    
    Args:
        original_code: The C source code as a string
        function_signature: The function signature to wrap
        parser: tree-sitter Parser instance
    
    Returns:
        Modified code with wrapper function, or original code if wrapping fails
    """
    try:
        # Normalize whitespace in signature
        function_signature = ' '.join(function_signature.split())
        
        # Only wrap functions declared as 'static'
        if 'static' not in function_signature.split():
            print(f"Skipping non-static function: {function_signature}")
            return original_code
        
        # Extract function name from signature
        m = re.search(r'\b([A-Za-z_][A-Za-z0-9_]*)\s*\(', function_signature)
        if not m:
            print(f"Could not parse function name from signature (skipping): {function_signature}")
            return original_code
        
        func_name = m.group(1).strip()
        
        # Extract return type
        ret_type_match = re.search(r'static\s+(.+?)\s+' + re.escape(func_name), function_signature)
        if not ret_type_match:
            print(f"Could not determine return type (skipping): {function_signature}")
            return original_code
        
        ret_type = ret_type_match.group(1).strip()
        
        # Parse the code with tree-sitter to find function
        c_code = original_code.encode('utf-8')
        tree = parser.parse(c_code)
        
        # Find the function definition in the AST
        func_node = find_function(tree.root_node, func_name, c_code)
        if not func_node:
            print(f"Could not find function {func_name} in AST — skipping wrapper.")
            return original_code
        
        # Extract parameters using tree-sitter
        params, param_names, is_variadic = extract_function_params(func_node, c_code)
        
        # Handle variadic functions
        if is_variadic:
            print(f"Warning: {func_name} is variadic - cannot create perfect wrapper")
            print(f"  Wrapper will only forward non-variadic parameters")
        
        # Build wrapper parameters and call arguments
        if not params or params == ['void']:
            wrapper_params = "void"
            call_args = ""
        else:
            # For variadic functions, include ... in wrapper signature
            if is_variadic:
                wrapper_params = ", ".join(params) + ", ..."
                call_args = ", ".join(param_names)
            else:
                wrapper_params = ", ".join(params)
                call_args = ", ".join(param_names) if param_names else ""
        
        # Get the end position of the function body from tree-sitter
        body_end_byte = func_node.end_byte
        
        # Look for IMMEDIATE preprocessor directives after the function
        insertion_point = body_end_byte
        remaining_code = original_code[body_end_byte:body_end_byte + 200]
        
        directive_match = re.search(r'^(\s|/\*.*?\*/|//.*$)*?(#\s*(?:else|endif|ifdef|ifndef|if)\b)', 
                                   remaining_code, re.MULTILINE | re.DOTALL)
        
        if directive_match:
            directive_pos = directive_match.start(2)
            insertion_point = body_end_byte + directive_pos
            print(f"Found immediate preprocessor directive after function {func_name}, inserting wrapper before it")
        
        # Build wrapper function
        wrapper = f"\n/* Auto-generated test wrapper */\n"
        wrapper += f"{ret_type} test_{func_name}({wrapper_params}) {{\n"
        
        # For variadic functions, we cannot perfectly forward, so just call with named params
        if is_variadic:
            wrapper += f"    /* WARNING: Variadic function - wrapper does not forward varargs */\n"
            # Can't actually call the variadic function properly without va_list magic
            # This is a limitation - you'd need manual wrapper for variadic functions
            if ret_type == "void":
                wrapper += f"    /* Cannot auto-generate wrapper for variadic void function */\n"
            else:
                wrapper += f"    /* Cannot auto-generate wrapper for variadic function */\n"
                wrapper += f"    return ({ret_type})0; /* Placeholder */\n"
        else:
            # Normal function call
            if not call_args:
                call_expr = f"{func_name}()"
            else:
                call_expr = f"{func_name}({call_args})"
            
            if ret_type == "void":
                wrapper += f"    {call_expr};\n"
            else:
                wrapper += f"    return {call_expr};\n"
        
        wrapper += "}\n"
        
        # Insert wrapper at the determined insertion point
        modified = original_code[:insertion_point] + wrapper + original_code[insertion_point:]
        print(f"✓ Inserted wrapper test_{func_name} after function {func_name}")
        return modified
        
    except Exception as e:
        print(f"Error creating wrapper for {function_signature}: {e}")
        import traceback
        traceback.print_exc()
        return original_code


def find_function(node, func_name, c_code):
    """Recursively find function definition by name"""
    if node.type == 'function_definition':
        for child in node.children:
            if child.type == 'function_declarator' or child.type == 'pointer_declarator':
                func_decl = child if child.type == 'function_declarator' else None
                if child.type == 'pointer_declarator':
                    for subchild in child.children:
                        if subchild.type == 'function_declarator':
                            func_decl = subchild
                            break
                
                if func_decl:
                    for subchild in func_decl.children:
                        if subchild.type == 'identifier':
                            name = c_code[subchild.start_byte:subchild.end_byte].decode('utf-8')
                            if name == func_name:
                                return node
    
    for child in node.children:
        result = find_function(child, func_name, c_code)
        if result:
            return result
    return None


def extract_function_params(func_node, c_code):
    """
    Extract parameter declarations and names from a function node.
    
    Returns:
        tuple: (list of parameter declarations, list of parameter names, is_variadic)
    """
    params = []
    param_names = []
    is_variadic = False
    
    for child in func_node.children:
        if child.type == 'function_declarator':
            for subchild in child.children:
                if subchild.type == 'parameter_list':
                    params, param_names, is_variadic = extract_parameters(subchild, c_code)
        elif child.type == 'pointer_declarator':
            for subchild in child.children:
                if subchild.type == 'function_declarator':
                    for param_child in subchild.children:
                        if param_child.type == 'parameter_list':
                            params, param_names, is_variadic = extract_parameters(param_child, c_code)
    
    return params, param_names, is_variadic


def extract_parameters(param_list_node, c_code):
    """
    Extract parameter declarations and names from a parameter_list node.
    
    Returns:
        tuple: (list of parameter declarations, list of parameter names, is_variadic)
    """
    params = []
    param_names = []
    is_variadic = False
    
    for param_child in param_list_node.children:
        if param_child.type == 'parameter_declaration':
            param_text = c_code[param_child.start_byte:param_child.end_byte].decode('utf-8')
            params.append(param_text.strip())
            
            # Extract parameter name
            param_name = extract_param_name(param_child, c_code)
            if param_name:
                param_names.append(param_name)
        elif param_child.type == 'variadic_parameter':
            # Found ... parameter
            is_variadic = True
    
    return params, param_names, is_variadic


def extract_param_name(param_node, c_code):
    """
    Extract parameter name from a parameter_declaration node.
    Handles various cases: simple identifiers, pointers, arrays, function pointers.
    """
    def find_identifier(node):
        """Recursively find the identifier (parameter name)"""
        if node.type == 'identifier':
            return c_code[node.start_byte:node.end_byte].decode('utf-8')
        
        # Navigate through declarators
        for child in node.children:
            if child.type in ['pointer_declarator', 'array_declarator', 
                             'function_declarator', 'parenthesized_declarator']:
                result = find_identifier(child)
                if result:
                    return result
            elif child.type == 'identifier':
                return c_code[child.start_byte:child.end_byte].decode('utf-8')
        
        return None
    
    return find_identifier(param_node)


if __name__ == "__main__":
    C_LANGUAGE = Language(tsc.language())
    parser = Parser(C_LANGUAGE)
    
    module_name = "pcre2"
    data_pipeline_dir = Path(__file__).parent
    libxml_dir = data_pipeline_dir.parent / module_name
    source_file_path = libxml_dir / "src" / "pcre2_match_next.c"

    # with open(source_file_path, 'r') as f:
    #     original_code = f.read()

    # Test with simple function
    # function_signature = "static void xmlVErrMemory(xmlValidCtxtPtr ctxt)"
    
    # Test with complex variadic function
    # function_signature = """static int
    # xmlDoErrValid(xmlValidCtxtPtr ctxt, xmlNodePtr node,
    #               xmlParserErrors code, int level,
    #               const xmlChar *str1, const xmlChar *str2, const xmlChar *str3,
    #               int int1,
    #               const char *msg, ...)"""#THis cannot work
    function_name = "do_bumpalong"
    function_signature = """static PCRE2_SIZE do_bumpalong(pcre2_match_data *match_data,
  PCRE2_SIZE offset)"""

    trimed_code = construct_function_context(function_name, source_file_path)
    modified_code = create_global_wrapper_functions(trimed_code, function_signature, parser)

    output_file_path = "dobump_with_wrappers.c"
    with open(output_file_path, 'w') as f:
        f.write(modified_code)

    print(f"Modified code with global wrappers written to {output_file_path}")