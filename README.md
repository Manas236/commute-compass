# Commute Compass

A command-line tool designed to simplify the daily commute by acting as a personal public transit assistant. Users can easily configure and save their frequently used transit stops and routes from various public transport networks (e.g., bus, train, subway). Leveraging a public transit API (such as London TFL, NYC MTA, or a regional equivalent that offers free API access), Commute Compass fetches real-time arrival predictions, service alerts, and potential disruptions for these saved points. All user configurations, including stop IDs and custom nicknames, are stored locally in an SQLite database or a flat JSON file. This allows commuters to quickly retrieve up-to-the-minute transit information directly from their terminal, eliminating the need to open web browsers or dedicated mobile apps, and enabling more informed travel decisions.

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
cd commute-compass
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

Run the main entry point to start Commute Compass.

## Project Structure

```
├── cli.py
├── config_manager.py
├── transit_api.py
├── commute_compass.py
├── display.py
├── notifications.py
├── input_validator.py
├── user_preferences.py
├── caching.py
├── requirements.txt
└── README.md
```

## Modules

- **cli**: Core module for cli functionality.
- **config**: Core module for config functionality.
- **api**: Core module for api functionality.
- **core**: Core module for core functionality.
- **display**: Core module for display functionality.

## Future Work

- [ ] Add comprehensive test suite
- [ ] Implement CI/CD pipeline
- [ ] Add Docker support
- [ ] Improve error handling and edge cases
- [ ] Add configuration documentation
- [ ] Performance optimization

## License

This project is licensed under the MIT License.
