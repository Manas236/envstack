import json
from pathlib import Path
from typing import Dict, List, Optional

# Assume these utility functions are provided by envstack.utils
# In a real project, these would be imported as:
# from envstack.utils import read_env_file, write_env_file, read_json_file, write_json_file

# Placeholder implementations for utils functions for standalone execution/testing.
# These implementations should be replaced by actual imports from envstack.utils
# when integrating into the full EnvStack project.
def read_env_file(file_path: Path) -> Dict[str, str]:
    """Reads environment variables from a .env style file."""
    if not file_path.exists():
        raise FileNotFoundError(f"Environment file not found: {file_path}")
    env_vars = {}
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' in line:
                key, value = line.split('=', 1)
                env_vars[key.strip()] = value.strip()
    return env_vars

def write_env_file(file_path: Path, env_vars: Dict[str, str]):
    """Writes environment variables to a .env style file."""
    with open(file_path, 'w', encoding='utf-8') as f:
        for key, value in env_vars.items():
            f.write(f"{key}={value}\n")

def read_json_file(file_path: Path) -> Dict[str, str]:
    """Reads environment variables from a JSON file."""
    if not file_path.exists():
        raise FileNotFoundError(f"JSON file not found: {file_path}")
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        # Ensure all values are strings, as expected for environment variables
        return {k: str(v) for k, v in data.items()}

def write_json_file(file_path: Path, env_vars: Dict[str, str]):
    """Writes environment variables to a JSON file."""
    # Ensure keys and values are strings, as expected for environment variables
    serializable_data = {str(k): str(v) for k, v in env_vars.items()}
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(serializable_data, f, indent=2)

# Custom Exceptions for EnvStack
class EnvStackError(Exception):
    """Base exception for EnvStack errors."""
    pass

class ProfileNotFoundError(EnvStackError):
    """Raised when a specified profile does not exist."""
    def __init__(self, profile_name: str, profiles_dir: Path):
        super().__init__(f"Profile '{profile_name}' not found in '{profiles_dir}'.")
        self.profile_name = profile_name
        self.profiles_dir = profiles_dir

class ProfileAlreadyExistsError(EnvStackError):
    """Raised when trying to save a profile that already exists without force."""
    def __init__(self, profile_name: str, profile_path: Path):
        super().__init__(f"Profile '{profile_name}' already exists at '{profile_path}'. Use --force to overwrite.")
        self.profile_name = profile_name
        self.profile_path = profile_path

class InvalidProfileFormatError(EnvStackError):
    """Raised when an unsupported profile format is specified."""
    def __init__(self, format_name: str):
        super().__init__(f"Invalid profile format: '{format_name}'. Supported formats are 'env' and 'json'.")
        self.format_name = format_name

class ConfigManager:
    """
    Manages the creation, loading, listing, and deletion of environment profiles.
    Profiles are stored as flat files (e.g., .env or JSON) in a designated directory.
    """

    SUPPORTED_FORMATS = {'env', 'json'}
    DEFAULT_FORMAT = 'env'

    def __init__(self, profiles_dir: Path):
        """
        Initializes the ConfigManager with the path to the profiles directory.

        Args:
            profiles_dir: The pathlib.Path object pointing to the directory
                          where environment profiles are stored.
        """
        self.profiles_dir = profiles_dir
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

    def _get_profile_path(self, profile_name: str, format: Optional[str] = None) -> Optional[Path]:
        """
        Helper to get the full path for a profile.

        If 'format' is specified, it returns the path for that specific format,
        regardless of whether the file exists. This is useful for `save_profile`.

        If 'format' is None, it checks for existing files in a preferred order
        ('.env' then '.json') and returns the path of the first one found.
        This is useful for `load_profile` and `delete_profile`.

        Args:
            profile_name: The base name of the profile (without extension).
            format: The specific format to look for ('env' or 'json'). If None,
                    check for any existing profile format.

        Returns:
            A Path object to the profile file if found or if a format is specified,
            otherwise None if no existing profile is found and no format is specified.

        Raises:
            InvalidProfileFormatError: If an unsupported format is specified.
        """
        if format:
            if format not in self.SUPPORTED_FORMATS:
                raise InvalidProfileFormatError(format)
            return self.profiles_dir / f"{profile_name}.{format}"
        else:
            # Check for existing profiles in preferred order for loading/deletion
            for ext in [self.DEFAULT_FORMAT] + list(self.SUPPORTED_FORMATS - {self.DEFAULT_FORMAT}):
                path = self.profiles_dir / f"{profile_name}.{ext}"
                if path.is_file():
                    return path
            return None

    def _determine_profile_format(self, profile_path: Path) -> str:
        """Determines the format of a profile based on its file extension."""
        suffix = profile_path.suffix.lstrip('.')
        if suffix in self.SUPPORTED_FORMATS:
            return suffix
        raise InvalidProfileFormatError(f"Unknown file extension for profile: {profile_path.name}")

    def list_profiles(self) -> List[str]:
        """
        Lists all available environment profiles in the profiles directory.

        Returns:
            A list of unique profile names (without file extensions), sorted alphabetically.
        """
        profiles = set()
        for ext in self.SUPPORTED_FORMATS:
            for file_path in self.profiles_dir.glob(f"*.{ext}"):
                profiles.add(file_path.stem)
        return sorted(list(profiles))

    def profile_exists(self, profile_name: str) -> bool:
        """
        Checks if a profile with the given name exists in any supported format.

        Args:
            profile_name: The name of the profile to check.

        Returns:
            True if the profile exists, False otherwise.
        """
        return self._get_profile_path(profile_name) is not None

    def load_profile(self, profile_name: str) -> Dict[str, str]:
        """
        Loads environment variables from a specified profile.

        Args:
            profile_name: The name of the profile to load.

        Returns:
            A dictionary containing the environment variables from the profile.

        Raises:
            ProfileNotFoundError: If the specified profile does not exist.
            InvalidProfileFormatError: If the profile has an unsupported format (should be caught earlier).
            EnvStackError: For other file reading or parsing errors.
        """
        profile_path = self._get_profile_path(profile_name)

        if not profile_path or not profile_path.is_file():
            raise ProfileNotFoundError(profile_name, self.profiles_dir)

        profile_format = self._determine_profile_format(profile_path)

        try:
            if profile_format == 'env':
                return read_env_file(profile_path)
            elif profile_format == 'json':
                return read_json_file(profile_path)
            # This 'else' block should ideally not be reached if _determine_profile_format is robust
            else:
                raise InvalidProfileFormatError(f"Unsupported format for file {profile_path.name}")
        except FileNotFoundError: # Should be caught by initial check, but good for safety
            raise ProfileNotFoundError(profile_name, self.profiles_dir)
        except json.JSONDecodeError as e:
            raise EnvStackError(f"Error parsing JSON profile '{profile_name}' at '{profile_path}': {e}")
        except Exception as e:
            raise EnvStackError(f"An unexpected error occurred while loading profile '{profile_name}' from '{profile_path}': {e}")

    def save_profile(self,
                     profile_name: str,
                     env_vars: Dict[str, str],
                     force: bool = False,
                     format: str = DEFAULT_FORMAT) -> Path:
        """
        Saves a dictionary of environment variables as a new profile.

        If a profile with the same `profile_name` but a different format already exists,
        and `force` is True, the old profile will be deleted before saving the new one.
        If `force` is False, `ProfileAlreadyExistsError` will be raised.

        Args:
            profile_name: The name of the profile to save.
            env_vars: A dictionary of environment variables to store.
            force: If True, overwrite an existing profile (even if different format).
                   If False, raise ProfileAlreadyExistsError if any profile with the
                   same name exists.
            format: The format to save the profile in ('env' or 'json'). Defaults to 'env'.

        Returns:
            The Path object to the newly created or updated profile file.

        Raises:
            ProfileAlreadyExistsError: If a profile with the same name exists and force is False.
            InvalidProfileFormatError: If an unsupported format is specified.
            EnvStackError: For other file writing errors.
        """
        if format not in self.SUPPORTED_FORMATS:
            raise InvalidProfileFormatError(format)

        target_profile_path = self._get_profile_path(profile_name, format=format)
        existing_profile_path_any_format = self._get_profile_path(profile_name, format=None)

        if existing_profile_path_any_format:
            if existing_profile_path_any_format == target_profile_path:
                # Profile exists in the exact same format
                if not force:
                    raise ProfileAlreadyExistsError(profile_name, target_profile_path)
            else:
                # Profile exists but in a different format (e.g., .env exists, trying to save as .json)
                if not force:
                    raise ProfileAlreadyExistsError(profile_name, existing_profile_path_any_format)
                else:
                    # If force is true, delete the old conflicting format profile
                    try:
                        existing_profile_path_any_format.unlink()
                    except OSError as e:
                        raise EnvStackError(
                            f"Could not delete conflicting profile '{profile_name}' "
                            f"at '{existing_profile_path_any_format}' before saving: {e}"
                        )
                    except Exception as e:
                        raise EnvStackError(
                            f"An unexpected error occurred while deleting conflicting profile "
                            f"'{profile_name}' at '{existing_profile_path_any_format}': {e}"
                        )

        try:
            if format == 'env':
                write_env_file(target_profile_path, env_vars)
            elif format == 'json':
                write_json_file(target_profile_path, env_vars)
            return target_profile_path
        except Exception as e:
            raise EnvStackError(f"An error occurred while saving profile '{profile_name}' to '{target_profile_path}': {e}")

    def delete_profile(self, profile_name: str) -> None:
        """
        Deletes a specified environment profile.

        Args:
            profile_name: The name of the profile to delete.

        Raises:
            ProfileNotFoundError: If the specified profile does not exist.
            EnvStackError: For other file deletion errors.
        """
        profile_path = self._get_profile_path(profile_name)

        if not profile_path or not profile_path.is_file():
            raise ProfileNotFoundError(profile_name, self.profiles_dir)

        try:
            profile_path.unlink()
        except OSError as e:
            raise EnvStackError(f"Error deleting profile '{profile_name}' at '{profile_path}': {e}")
        except Exception as e:
            raise EnvStackError(f"An unexpected error occurred while deleting profile '{profile_name}': {e}")