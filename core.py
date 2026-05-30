import os
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# --- Configuration Constants ---
APP_NAME = "envstack"
PROFILE_DIR_NAME = "profiles"
PROFILE_FILE_EXTENSION = ".env"
CONFIG_DIR_ENV_VAR = "ENVSTACK_CONFIG_DIR" # Allows overriding the default config location

class EnvStackError(Exception):
    """Base exception for EnvStack errors."""
    pass

class ProfileNotFoundError(EnvStackError):
    """Raised when a specified profile does not exist."""
    pass

class ProfileAlreadyExistsError(EnvStackError):
    """Raised when trying to save a profile that already exists without overwrite."""
    pass

def _get_app_config_dir() -> Path:
    """
    Determines the application's configuration directory.
    Prioritizes ENVSTACK_CONFIG_DIR, then XDG_CONFIG_HOME, then ~/.config/envstack, then ~/.envstack.
    Ensures the directory exists and has restrictive permissions (0o700).
    """
    if CONFIG_DIR_ENV_VAR in os.environ:
        config_dir = Path(os.environ[CONFIG_DIR_ENV_VAR]).expanduser().resolve()
    elif os.name == 'posix': # Linux, macOS, BSD
        xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
        if xdg_config_home:
            config_dir = Path(xdg_config_home).expanduser() / APP_NAME
        else:
            config_dir = Path.home() / ".config" / APP_NAME
    elif os.name == 'nt': # Windows
        app_data = os.environ.get("APPDATA")
        if app_data:
            config_dir = Path(app_data) / APP_NAME
        else:
            # Fallback for Windows if APPDATA is not set (unlikely)
            config_dir = Path.home() / f".{APP_NAME}"
    else: # Generic fallback for unknown OS
        config_dir = Path.home() / f".{APP_NAME}"

    config_dir.mkdir(parents=True, exist_ok=True)
    
    # Set restrictive permissions for the config directory: rwx for owner only (0o700)
    # The .chmod() method from pathlib sets permissions directly.
    # We remove the check for current permissions using stat, and simply apply the desired permissions.
    try:
        config_dir.chmod(0o700)
    except OSError as e:
        # Log this but don't fail, as permissions might be tricky on some systems
        # (e.g., network drives, filesystems without permission support).
        import logging
        logging.warning(f"Could not set permissions for config directory {config_dir}: {e}")

    return config_dir

def get_profiles_dir() -> Path:
    """
    Returns the absolute path to the directory where profiles are stored.
    Creates the directory if it doesn't exist and ensures it's within the
    application's config directory.
    """
    profiles_dir = _get_app_config_dir() / PROFILE_DIR_NAME
    profiles_dir.mkdir(parents=True, exist_ok=True)
    return profiles_dir

def _get_profile_path(profile_name: str) -> Path:
    """
    Returns the full path to a profile file given its name.
    """
    return get_profiles_dir() / f"{profile_name}{PROFILE_FILE_EXTENSION}"

def _parse_env_line(line: str) -> Optional[Tuple[str, str]]:
    """
    Parses a single line from an .env file.
    Handles comments, empty lines, and basic KEY=VALUE parsing.
    Supports single and double quoted values and unescapes backslashes/double quotes
    within double-quoted values.
    """
    line = line.strip()
    if not line or line.startswith('#'):
        return None

    if '=' not in line:
        # Lines without an '=' are ignored as invalid for KEY=VALUE parsing.
        return None

    key, value = line.split('=', 1)
    key = key.strip()
    value = value.strip()

    # Remove outer quotes and unescape internal content if quoted
    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1] # Remove outer quotes
        # Unescape backslashes and double quotes
        value = value.replace('\\"', '"').replace('\\\\', '\\')
    elif value.startswith("'") and value.endswith("'"):
        value = value[1:-1] # Remove outer quotes. Single quoted values are literal.

    return key, value

def _format_env_line(key: str, value: str) -> str:
    """
    Formats a key-value pair into an .env file line.
    Adds double quotes around values if they contain spaces or special characters
    (like #, =, ', ", \) and escapes internal double quotes and backslashes.
    """
    # Characters that typically require a value to be quoted in .env files
    # to maintain integrity upon parsing.
    needs_quotes = False
    if not value or ' ' in value or '#' in value or '=' in value or '\\' in value or '"' in value or "'" in value:
        needs_quotes = True

    if needs_quotes:
        # Use double quotes for safety.
        # Escape existing double quotes and backslashes within the value.
        formatted_value = value.replace('\\', '\\\\').replace('"', '\\"')
        return f'{key}="{formatted_value}"'
    else:
        # No quotes needed for simple values
        return f'{key}={value}'

def list_profiles() -> List[str]:
    """
    Lists all available environment profiles by scanning the profiles directory.

    Returns:
        A sorted list of profile names (filenames without the extension).
    """
    profiles_dir = get_profiles_dir()
    profiles = []
    for file_path in profiles_dir.iterdir():
        if file_path.is_file() and file_path.suffix == PROFILE_FILE_EXTENSION:
            profiles.append(file_path.stem)
    profiles.sort()
    return profiles

def load_profile(profile_name: str) -> Dict[str, str]:
    """
    Loads environment variables from a specified profile file.

    Args:
        profile_name: The name of the profile to load.

    Returns:
        A dictionary of environment variables (key-value pairs).

    Raises:
        ProfileNotFoundError: If the profile file does not exist.
        EnvStackError: For issues reading or parsing the profile file.
    """
    profile_path = _get_profile_path(profile_name)
    if not profile_path.is_file():
        raise ProfileNotFoundError(f"Profile '{profile_name}' not found at {profile_path}")

    env_vars: Dict[str, str] = {}
    try:
        with profile_path.open('r', encoding='utf-8') as f:
            for line in f:
                parsed = _parse_env_line(line)
                if parsed:
                    key, value = parsed
                    env_vars[key] = value
    except IOError as e:
        raise EnvStackError(f"Error reading profile '{profile_name}': {e}")
    except Exception as e:
        # Catch any other unexpected parsing errors
        raise EnvStackError(f"Error parsing profile '{profile_name}': {type(e).__name__}: {e}")

    return env_vars

def save_profile(profile_name: str, env_vars: Dict[str, str], overwrite: bool = False) -> None:
    """
    Saves a dictionary of environment variables into a new or existing profile file.

    Args:
        profile_name: The name of the profile to save.
        env_vars: A dictionary of environment variables to save.
        overwrite: If True, overwrite the profile if it already exists.
                   If False and the profile exists, a ProfileAlreadyExistsError is raised.

    Raises:
        ProfileAlreadyExistsError: If overwrite is False and the profile exists.
        EnvStackError: For issues writing the profile file.
    """
    profile_path = _get_profile_path(profile_name)

    if profile_path.is_file() and not overwrite:
        raise ProfileAlreadyExistsError(
            f"Profile '{profile_name}' already exists. Use --overwrite to replace it."
        )

    try:
        with profile_path.open('w', encoding='utf-8') as f:
            # Write in sorted order for consistency and easier diffs
            for key in sorted(env_vars.keys()):
                value = env_vars[key]
                f.write(_format_env_line(key, value) + '\n')
        
        # Set restrictive permissions for the profile file: rw for owner only (0o600)
        try:
            profile_path.chmod(0o600)
        except OSError as e:
            import logging
            logging.warning(f"Could not set permissions for profile {profile_path}: {e}")

    except IOError as e:
        raise EnvStackError(f"Error writing profile '{profile_name}': {e}")


def delete_profile(profile_name: str) -> None:
    """
    Deletes a specified environment profile file.

    Args:
        profile_name: The name of the profile to delete.

    Raises:
        ProfileNotFoundError: If the profile file does not exist.
        EnvStackError: For issues deleting the profile file.
    """
    profile_path = _get_profile_path(profile_name)

    if not profile_path.is_file():
        raise ProfileNotFoundError(f"Profile '{profile_name}' not found at {profile_path}")

    try:
        os.remove(profile_path)
    except OSError as e:
        raise EnvStackError(f"Error deleting profile '{profile_name}': {e}")

def delete_all_profiles() -> None:
    """
    Deletes all environment profiles and the profiles directory itself.

    Raises:
        EnvStackError: For issues deleting the directory.
    """
    profiles_dir = get_profiles_dir()
    if not profiles_dir.is_dir():
        # Directory does not exist, nothing to delete
        return 

    try:
        shutil.rmtree(profiles_dir)
    except OSError as e:
        raise EnvStackError(f"Error deleting profiles directory '{profiles_dir}': {e}")