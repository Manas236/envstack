from typing import Dict

def _quote_value(value: str) -> str:
    """
    Quotes a string value for .env file serialization if necessary.

    The value is enclosed in double quotes if it contains spaces or
    characters that might be interpreted specially by the shell (e.g., #, &, |, $).
    Backslashes and double quotes within the value are escaped.
    Newline characters are replaced with escaped newlines (`\\n`).

    Args:
        value: The string value to quote.

    Returns:
        The quoted or unquoted string.
    """
    if not isinstance(value, str):
        # Coerce non-string values to string, as environment variables are always strings.
        value = str(value)

    if not value:
        return ''

    # Characters that typically require quoting in shell contexts.
    # This list aims to be robust for .env files that might be sourced or parsed.
    # It includes common delimiters, operators, and special characters.
    special_chars = ' #;&|<>()*?![]$`"\'' # Single quote is also special if unquoted.

    # Determine if quoting is necessary
    needs_quoting = False
    if ' ' in value:
        needs_quoting = True
    elif '\n' in value: # Newlines always require quoting and escaping
        needs_quoting = True
    else:
        for char in special_chars:
            if char in value:
                needs_quoting = True
                break

    if needs_quoting:
        # Escape backslashes and double quotes first, as they are special within double quotes.
        escaped_value = value.replace('\\', '\\\\').replace('"', '\\"')
        # Replace actual newline characters with their escaped form for single-line representation.
        escaped_value = escaped_value.replace('\n', '\\n')
        return f'"{escaped_value}"'
    else:
        # If no special characters or spaces, return as is to avoid unnecessary quoting.
        return value

def serialize_profile_to_env_string(profile_data: Dict[str, str]) -> str:
    """
    Serializes a dictionary of environment variables into an .env-style string.

    Each key-value pair is formatted as 'KEY=VALUE'. Values are quoted
    and special characters are escaped if necessary to ensure proper parsing
    by shell environments or compatible .env parsers.

    Args:
        profile_data: A dictionary where keys are environment variable names
                      (strings) and values are their corresponding string values.

    Returns:
        A multiline string representing the environment profile in .env format.
        Each line is terminated by a newline character, and the entire string
        ends with a final newline for file hygiene.

    Raises:
        TypeError: If `profile_data` is not a dictionary.
    """
    if not isinstance(profile_data, dict):
        raise TypeError("profile_data must be a dictionary.")

    lines = []
    # Sort keys for consistent output, which aids in diffing and testing.
    for key in sorted(profile_data.keys()):
        value = profile_data[key]

        if not isinstance(key, str):
            # Coerce non-string keys to string, as environment variable names are strings.
            key = str(key)

        # Clean the key: strip leading/trailing whitespace.
        cleaned_key = key.strip()

        # Get the properly quoted/escaped value.
        quoted_value = _quote_value(value)

        lines.append(f"{cleaned_key}={quoted_value}")

    # Join all lines and add a final newline, which is common practice for text files.
    return '\n'.join(lines) + '\n'