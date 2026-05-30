import os

# --- Constants for Shell Types ---
SHELL_TYPE_BASH_ZSH = "bash_zsh"
SHELL_TYPE_FISH = "fish"

# Identifiers used to detect shell type from SHELL environment variable base name
BASH_ZSH_IDENTIFIERS = {"bash", "zsh", "sh", "dash", "ksh"}
FISH_IDENTIFIERS = {"fish"}


def _get_current_shell_type() -> str:
    """
    Detects the current shell type based on the SHELL environment variable.
    Falls back to 'bash_zsh' if detection fails or is ambiguous.

    Returns:
        A string representing the detected shell type ('bash_zsh' or 'fish').
    """
    shell_path = os.environ.get("SHELL", "").lower()
    if shell_path:
        # Extract base name from path (e.g., /bin/bash -> bash)
        shell_name = os.path.basename(shell_path)
        if shell_name in BASH_ZSH_IDENTIFIERS:
            return SHELL_TYPE_BASH_ZSH
        elif shell_name in FISH_IDENTIFIERS:
            return SHELL_TYPE_FISH

    # Default to bash/zsh compatible commands if shell cannot be determined
    # or is not explicitly supported, as it's the most common and compatible.
    return SHELL_TYPE_BASH_ZSH


def _custom_quote(value: str) -> str:
    """
    Quotes a string value for safe use in shell commands.
    This implementation mimics shlex.quote behavior for basic cases,
    primarily for POSIX-like shells, by wrapping values in single quotes
    and handling internal single quotes by escaping them.
    This also works for fish shell variable assignments where the value
    is treated as a single argument.
    """
    if not value:
        return "''"
    # If the value contains a single quote, we need to break out of the single-quoted string
    # and re-enter. Example: 'foo'bar' becomes 'foo'\''bar'
    if "'" in value:
        return "'" + value.replace("'", "'\\''") + "'"
    else:
        # If no single quotes, simply wrap the entire string in single quotes.
        # This safely handles spaces, newlines, glob characters, etc.
        return "'" + value + "'"


def _quote_value(value: str, shell_type: str) -> str:
    """
    Quotes a string value for safe use in shell commands, specific to the shell type.
    """
    # The custom_quote function provides a robust quoting mechanism that works
    # for both POSIX-like shells and the fish shell for variable assignments.
    return _custom_quote(value)


def _generate_set_command(key: str, value: str, shell_type: str) -> str:
    """
    Generates a shell command to set an environment variable.

    Args:
        key: The name of the environment variable.
        value: The value to assign to the environment variable.
        shell_type: The type of shell (e.g., SHELL_TYPE_BASH_ZSH, SHELL_TYPE_FISH).

    Returns:
        A string containing the shell command.
    """
    quoted_value = _quote_value(value, shell_type)
    if shell_type == SHELL_TYPE_BASH_ZSH:
        return f"export {key}={quoted_value}"
    elif shell_type == SHELL_TYPE_FISH:
        # Fish 'set -gx' for global and exported variables.
        # Value is passed as a separate argument.
        return f"set -gx {key} {quoted_value}"
    else:
        # Fallback to bash/zsh command format for unknown types
        return f"export {key}={quoted_value}"


def _generate_unset_command(key: str, shell_type: str) -> str:
    """
    Generates a shell command to unset an environment variable.

    Args:
        key: The name of the environment variable to unset.
        shell_type: The type of shell (e.g., SHELL_TYPE_BASH_ZSH, SHELL_TYPE_FISH).

    Returns:
        A string containing the shell command.
    """
    if shell_type == SHELL_TYPE_BASH_ZSH:
        return f"unset {key}"
    elif shell_type == SHELL_TYPE_FISH:
        return f"set -e {key}"  # 'set -e' erases (unsets) a variable in fish
    else:
        # Fallback to bash/zsh command format for unknown types
        return f"unset {key}"


def generate_load_commands(env_vars: dict, shell_type: str = None) -> str:
    """
    Generates a sequence of shell commands to set multiple environment variables.
    The output is a single string suitable for `eval` in a shell.

    Args:
        env_vars: A dictionary where keys are environment variable names and values
                  are their desired string values.
        shell_type: The type of shell (e.g., 'bash_zsh' or 'fish').
                    If None, tries to detect the current shell or defaults to 'bash_zsh'.

    Returns:
        A string containing shell commands, separated by newlines, with a trailing newline.
    """
    detected_shell_type = shell_type if shell_type else _get_current_shell_type()

    commands = []
    # Add a comment to make the output more identifiable in the user's shell history/output
    commands.append(f"# EnvStack: Loading environment profile ({detected_shell_type})")

    # Sort keys for consistent output order
    for key, value in sorted(env_vars.items()):
        commands.append(_generate_set_command(key, str(value), detected_shell_type))

    # Ensure a trailing newline for cleaner `eval` execution
    return "\n".join(commands) + "\n"


def generate_unload_commands(env_vars_to_unset: list, shell_type: str = None) -> str:
    """
    Generates a sequence of shell commands to unset multiple environment variables.
    The output is a single string suitable for `eval` in a shell.

    Args:
        env_vars_to_unset: A list of environment variable names to unset.
        shell_type: The type of shell (e.g., 'bash_zsh' or 'fish').
                    If None, tries to detect the current shell or defaults to 'bash_zsh'.

    Returns:
        A string containing shell commands, separated by newlines, with a trailing newline.
    """
    detected_shell_type = shell_type if shell_type else _get_current_shell_type()

    commands = []
    commands.append(f"# EnvStack: Unloading environment variables ({detected_shell_type})")

    # Sort keys for consistent output order
    for key in sorted(env_vars_to_unset):
        commands.append(_generate_unset_command(key, detected_shell_type))

    # Ensure a trailing newline for cleaner `eval` execution
    return "\n".join(commands) + "\n"


def generate_reset_commands(previous_env_vars: dict, new_env_vars: dict, shell_type: str = None) -> str:
    """
    Generates shell commands to transition from a 'previous' set of environment variables
    to a 'new' set. This involves unsetting variables no longer present in the new set
    and then setting/updating variables from the new set.

    Args:
        previous_env_vars: A dictionary of environment variables that were previously managed
                           by EnvStack (keys are var names). Only the keys are used to
                           determine which variables might need to be unset.
        new_env_vars: A dictionary of environment variables for the new profile to load.
        shell_type: The type of shell (e.g., 'bash_zsh' or 'fish').
                    If None, tries to detect the current shell or defaults to 'bash_zsh'.

    Returns:
        A string containing shell commands, separated by newlines, with a trailing newline.
    """
    detected_shell_type = shell_type if shell_type else _get_current_shell_type()

    commands = []
    commands.append(f"# EnvStack: Resetting/Switching environment profile ({detected_shell_type})")

    # 1. Unset variables that were in previous_env_vars but are not in new_env_vars.
    # This ensures old, irrelevant variables are removed.
    vars_to_unset = sorted(list(set(previous_env_vars.keys()) - set(new_env_vars.keys())))
    if vars_to_unset:
        commands.append("# Unsetting variables no longer present in the new profile:")
        for key in vars_to_unset:
            commands.append(_generate_unset_command(key, detected_shell_type))

    # 2. Set/update all variables from new_env_vars.
    # This covers new variables and updates values for existing ones.
    vars_to_set_or_update = sorted(new_env_vars.items())
    if vars_to_set_or_update:
        commands.append("# Setting/Updating variables for the new profile:")
        for key, value in vars_to_set_or_update:
            commands.append(_generate_set_command(key, str(value), detected_shell_type))

    # Ensure a trailing newline for cleaner `eval` execution
    return "\n".join(commands) + "\n"