# EnvStack

EnvStack is a command-line utility designed to streamline the management of environment variables across various development projects or operational contexts. Instead of manually setting, unsetting, or remembering complex `export` commands, users can define distinct "environment profiles" which are stored as simple flat files (e.g., `.env` style or JSON). The utility allows for quickly loading a specific profile, saving the current environment into a new profile, listing all available profiles, and cleaning up old ones. This is particularly useful for developers who frequently switch between projects requiring different API keys, database connection strings, Python virtual environments, or SDK paths, ensuring a consistent and error-free setup with minimal effort. The tool outputs shell commands that can be `eval`uated to dynamically adjust the current shell's environment, providing a flexible and powerful way to manage system settings without persistent system-wide changes.

## Table of Contents

- [Installation](#installation)
- [Usage](#usage)
- [Project Structure](#project-structure)
- [Modules](#modules)
- [Future Work](#future-work)
- [License](#license)

## Installation

```bash
git clone <repo-url>
cd envstack
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

Run the main entry point to start EnvStack.

## Project Structure

```
├── cli.py
├── core.py
├── profile_manager.py
├── shell_output.py
├── utils.py
├── profile_parser.py
├── config_manager.py
├── profile_serializer.py
├── requirements.txt
└── README.md
```

## Modules

- **cli**: Core module for cli functionality.
- **core**: Core module for core functionality.
- **profile**: Core module for profile functionality.
- **shell**: Core module for shell functionality.
- **utils**: Core module for utils functionality.

## Future Work

- [ ] Add comprehensive test suite
- [ ] Implement CI/CD pipeline
- [ ] Add Docker support
- [ ] Improve error handling and edge cases
- [ ] Add configuration documentation
- [ ] Performance optimization

## License

This project is licensed under the MIT License.
