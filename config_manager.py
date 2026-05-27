import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# Set up basic logging for the config manager.
# By default, only warnings and errors will be logged from this module.
# The main application can override this configuration.
logging.basicConfig(level=logging.WARNING, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

class ConfigManager:
    """
    Manages the Commute Compass application configuration, including saved transit
    stops, routes, and API settings. Configuration data is stored in a JSON file.

    The configuration file is typically located in a user-specific directory
    (e.g., ~/.commute_compass/config.json on Linux/macOS, or a similar path
    on Windows) to ensure user-specific settings are stored robustly.
    """

    # Default structure for the configuration file
    DEFAULT_CONFIG: Dict[str, Any] = {
        "stops": [],
        "routes": [],
        "api_settings": {}
    }
    APP_DIR_NAME: str = ".commute_compass" # Hidden directory in user's home
    CONFIG_FILE_NAME: str = "config.json"

    def __init__(self, config_file_path: Optional[Union[str, Path]] = None):
        """
        Initializes the ConfigManager.

        Args:
            config_file_path (Optional[Union[str, Path]]):
                Optional path to the configuration file. If None, a default path
                in the user's home directory (`~/.commute_compass/config.json`)
                will be used.
        """
        if config_file_path:
            self.config_file: Path = Path(config_file_path).resolve()
        else:
            self.config_dir: Path = Path.home() / self.APP_DIR_NAME
            self.config_file = self.config_dir / self.CONFIG_FILE_NAME
            # Ensure the configuration directory exists
            self.config_dir.mkdir(parents=True, exist_ok=True)

        self._config: Dict[str, Any] = {}
        self._load_config()

    def _load_config(self) -> None:
        """
        Loads the configuration from the JSON file.
        If the file does not exist or is malformed, it initializes with default settings.
        Any missing top-level keys in an existing file will be added from `DEFAULT_CONFIG`.
        """
        if not self.config_file.exists():
            logger.info(f"Configuration file not found at '{self.config_file}'. Creating with default settings.")
            self._config = self.DEFAULT_CONFIG.copy()
            self._save_config() # Save default config to file
            return

        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self._config = json.load(f)
            logger.debug(f"Configuration loaded from '{self.config_file}'.")
            
            # Ensure essential top-level keys exist if they were missing in an old/malformed config file
            for key, default_value in self.DEFAULT_CONFIG.items():
                if key not in self._config:
                    self._config[key] = default_value
                    logger.warning(f"Missing '{key}' key in config file. Initialized with default value.")
                    # If keys were missing, save to update the file structure
                    self._save_config()

        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON from '{self.config_file}': {e}. Initializing with default settings.")
            self._config = self.DEFAULT_CONFIG.copy()
            self._save_config() # Overwrite corrupted file with default
        except IOError as e:
            logger.error(f"Error reading configuration file '{self.config_file}': {e}. Initializing with default settings.")
            self._config = self.DEFAULT_CONFIG.copy()
            self._save_config() # Attempt to save default config

    def _save_config(self) -> None:
        """
        Saves the current configuration to the JSON file.
        """
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=4)
            logger.debug(f"Configuration saved to '{self.config_file}'.")
        except IOError as e:
            logger.error(f"Error writing configuration to '{self.config_file}': {e}")

    # --- Stop Management ---

    def add_stop(self, stop_id: str, nickname: str, api_source: str) -> bool:
        """
        Adds a new transit stop to the configuration.

        Args:
            stop_id (str): The unique identifier for the transit stop.
            nickname (str): A user-friendly name for the stop (e.g., "Home Bus Stop").
            api_source (str): The identifier for the API providing data for this stop
                              (e.g., "TFL", "MTA_NY").

        Returns:
            bool: True if the stop was added successfully, False if a stop with the
                  same ID already exists or inputs are invalid.
        """
        stop_id = stop_id.strip()
        nickname = nickname.strip()
        api_source = api_source.strip()

        if not all([stop_id, nickname, api_source]):
            logger.error("Stop ID, nickname, and API source cannot be empty.")
            return False

        # Ensure 'stops' key exists and is a list
        if not isinstance(self._config.get("stops"), list):
            self._config["stops"] = []

        if self.get_stop(stop_id):
            logger.warning(f"Stop with ID '{stop_id}' already exists. Use update_stop to modify.")
            return False

        new_stop = {
            "id": stop_id,
            "nickname": nickname,
            "api_source": api_source
        }
        self._config["stops"].append(new_stop)
        self._save_config()
        logger.info(f"Added stop: '{nickname}' ({stop_id}) from '{api_source}'.")
        return True

    def get_all_stops(self) -> List[Dict[str, str]]:
        """
        Retrieves all saved transit stops.

        Returns:
            List[Dict[str, str]]: A list of dictionaries, each representing a stop.
                                  Returns an empty list if no stops are configured or
                                  if the 'stops' key is not a list.
        """
        stops_list = self._config.get("stops", [])
        return stops_list if isinstance(stops_list, list) else []

    def get_stop(self, stop_id: str) -> Optional[Dict[str, str]]:
        """
        Retrieves a specific transit stop by its ID.

        Args:
            stop_id (str): The unique identifier of the stop to retrieve.

        Returns:
            Optional[Dict[str, str]]: A dictionary representing the stop if found,
                                      otherwise None.
        """
        stops_list = self.get_all_stops() # Use the getter to ensure list type
        return next((s for s in stops_list if s.get("id") == stop_id), None)

    def update_stop(self, stop_id: str, new_nickname: Optional[str] = None, new_api_source: Optional[str] = None) -> bool:
        """
        Updates the nickname or API source for an existing transit stop.

        Args:
            stop_id (str): The ID of the stop to update.
            new_nickname (Optional[str]): The new nickname for the stop. If None,
                                          the nickname will not be changed.
            new_api_source (Optional[str]): The new API source for the stop. If None,
                                            the API source will not be changed.

        Returns:
            bool: True if the stop was updated successfully, False if the stop was
                  not found or no valid updates were provided.
        """
        if not any([new_nickname is not None, new_api_source is not None]):
            logger.warning(f"No valid update provided for stop ID '{stop_id}'.")
            return False

        for stop in self._config.get("stops", []):
            if stop.get("id") == stop_id:
                updated = False
                if new_nickname is not None:
                    new_nickname_stripped = new_nickname.strip()
                    if stop.get("nickname") != new_nickname_stripped:
                        stop["nickname"] = new_nickname_stripped
                        updated = True
                if new_api_source is not None:
                    new_api_source_stripped = new_api_source.strip()
                    if stop.get("api_source") != new_api_source_stripped:
                        stop["api_source"] = new_api_source_stripped
                        updated = True
                if updated:
                    self._save_config()
                    logger.info(f"Updated stop ID '{stop_id}'.")
                    return True
        logger.warning(f"Stop with ID '{stop_id}' not found for update.")
        return False

    def delete_stop(self, stop_id: str) -> bool:
        """
        Deletes a transit stop from the configuration.

        Args:
            stop_id (str): The ID of the stop to delete.

        Returns:
            bool: True if the stop was deleted, False if not found.
        """
        initial_count = len(self.get_all_stops()) # Use getter for robustness
        self._config["stops"] = [s for s in self.get_all_stops() if s.get("id") != stop_id]
        if len(self._config["stops"]) < initial_count:
            self._save_config()
            logger.info(f"Deleted stop with ID '{stop_id}'.")
            return True
        logger.warning(f"Stop with ID '{stop_id}' not found for deletion.")
        return False

    # --- Route Management ---
    # Methods for managing routes are similar to stops but allow for more generic kwargs.

    def add_route(self, route_id: str, nickname: str, api_source: str, **kwargs: Any) -> bool:
        """
        Adds a new transit route to the configuration.
        Additional details can be passed as keyword arguments (e.g., 'direction', 'line_id').

        Args:
            route_id (str): The unique identifier for the transit route.
            nickname (str): A user-friendly name for the route (e.g., "Route 21 Bus").
            api_source (str): The identifier for the API providing data for this route.
            **kwargs: Any additional key-value pairs to store with the route (e.g., 'direction', 'line_id').

        Returns:
            bool: True if the route was added successfully, False if a route with the
                  same ID already exists or inputs are invalid.
        """
        route_id = route_id.strip()
        nickname = nickname.strip()
        api_source = api_source.strip()

        if not all([route_id, nickname, api_source]):
            logger.error("Route ID, nickname, and API source cannot be empty.")
            return False

        if not isinstance(self._config.get("routes"), list):
            self._config["routes"] = []

        if self.get_route(route_id):
            logger.warning(f"Route with ID '{route_id}' already exists. Use update_route to modify.")
            return False

        new_route = {
            "id": route_id,
            "nickname": nickname,
            "api_source": api_source,
            **{k: (v.strip() if isinstance(v, str) else v) for k, v in kwargs.items()}
        }
        self._config["routes"].append(new_route)
        self._save_config()
        logger.info(f"Added route: '{nickname}' ({route_id}) from '{api_source}'.")
        return True

    def get_all_routes(self) -> List[Dict[str, Any]]:
        """
        Retrieves all saved transit routes.

        Returns:
            List[Dict[str, Any]]: A list of dictionaries, each representing a route.
                                  Returns an empty list if no routes are configured.
        """
        routes_list = self._config.get("routes", [])
        return routes_list if isinstance(routes_list, list) else []

    def get_route(self, route_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves a specific transit route by its ID.

        Args:
            route_id (str): The unique identifier of the route to retrieve.

        Returns:
            Optional[Dict[str, Any]]: A dictionary representing the route if found,
                                      otherwise None.
        """
        routes_list = self.get_all_routes()
        return next((r for r in routes_list if r.get("id") == route_id), None)

    def update_route(self, route_id: str, **kwargs: Any) -> bool:
        """
        Updates details for an existing transit route.
        Valid keyword arguments are 'nickname', 'api_source', and any other custom fields.

        Args:
            route_id (str): The ID of the route to update.
            **kwargs: Key-value pairs of attributes to update. If a key exists, its value is
                      updated; if it's new, it's added. Values will be stripped if strings.

        Returns:
            bool: True if the route was updated successfully, False if the route was
                  not found or no valid updates were provided.
        """
        if not kwargs:
            logger.warning(f"No valid update provided for route ID '{route_id}'.")
            return False

        for route in self._config.get("routes", []):
            if route.get("id") == route_id:
                updated = False
                for key, value in kwargs.items():
                    processed_value = value.strip() if isinstance(value, str) else value
                    if route.get(key) != processed_value: # Only update if value changed
                        route[key] = processed_value
                        updated = True
                if updated:
                    self._save_config()
                    logger.info(f"Updated route ID '{route_id}'.")
                    return True
        logger.warning(f"Route with ID '{route_id}' not found for update.")
        return False

    def delete_route(self, route_id: str) -> bool:
        """
        Deletes a transit route from the configuration.

        Args:
            route_id (str): The ID of the route to delete.

        Returns:
            bool: True if the route was deleted, False if not found.
        """
        initial_count = len(self.get_all_routes())
        self._config["routes"] = [r for r in self.get_all_routes() if r.get("id") != route_id]
        if len(self._config["routes"]) < initial_count:
            self._save_config()
            logger.info(f"Deleted route with ID '{route_id}'.")
            return True
        logger.warning(f"Route with ID '{route_id}' not found for deletion.")
        return False

    # --- API Key/Settings Management ---

    def set_api_setting(self, api_source_id: str, setting_key: str, setting_value: str) -> None:
        """
        Sets a specific API setting (e.g., API key, app ID) for a given API source.

        Args:
            api_source_id (str): The identifier for the API source (e.g., "TFL").
            setting_key (str): The key for the setting (e.g., "api_key", "app_id").
            setting_value (str): The value for the setting.
        """
        api_source_id = api_source_id.strip()
        setting_key = setting_key.strip()
        setting_value = setting_value.strip()

        if not all([api_source_id, setting_key, setting_value]):
            logger.error("API source ID, setting key, and setting value cannot be empty.")
            return

        if "api_settings" not in self._config:
            self._config["api_settings"] = {}
        if api_source_id not in self._config["api_settings"]:
            self._config["api_settings"][api_source_id] = {}

        self._config["api_settings"][api_source_id][setting_key] = setting_value
        self._save_config()
        logger.info(f"Set API setting '{setting_key}' for '{api_source_id}'.")

    def get_api_setting(self, api_source_id: str, setting_key: str) -> Optional[str]:
        """
        Retrieves a specific API setting for a given API source.

        Args:
            api_source_id (str): The identifier for the API source.
            setting_key (str): The key for the setting to retrieve.

        Returns:
            Optional[str]: The setting value if found, otherwise None.
        """
        return self._config.get("api_settings", {}).get(api_source_id, {}).get(setting_key)

    def get_all_api_settings(self, api_source_id: str) -> Dict[str, str]:
        """
        Retrieves all API settings for a specific API source.

        Args:
            api_source_id (str): The identifier for the API source.

        Returns:
            Dict[str, str]: A dictionary of settings for the specified API source.
                            Returns an empty dictionary if the source is not found.
        """
        return self._config.get("api_settings", {}).get(api_source_id, {})

    def delete_api_setting(self, api_source_id: str, setting_key: str) -> bool:
        """
        Deletes a specific API setting for a given API source.

        Args:
            api_source_id (str): The identifier for the API source.
            setting_key (str): The key for the setting to delete.

        Returns:
            bool: True if the setting was deleted, False if not found.
        """
        if api_source_id in self._config.get("api_settings", {}):
            if setting_key in self._config["api_settings"][api_source_id]:
                del self._config["api_settings"][api_source_id][setting_key]
                if not self._config["api_settings"][api_source_id]: # Clean up empty source dict
                    del self._config["api_settings"][api_source_id]
                self._save_config()
                logger.info(f"Deleted API setting '{setting_key}' for '{api_source_id}'.")
                return True
        logger.warning(f"API setting '{setting_key}' for '{api_source_id}' not found for deletion.")
        return False

    def delete_api_source(self, api_source_id: str) -> bool:
        """
        Deletes all settings for a specific API source.

        Args:
            api_source_id (str): The identifier for the API source to delete.

        Returns:
            bool: True if the API source was deleted, False if not found.
        """
        if "api_settings" in self._config and api_source_id in self._config["api_settings"]:
            del self._config["api_settings"][api_source_id]
            self._save_config()
            logger.info(f"Deleted all API settings for '{api_source_id}'.")
            return True
        logger.warning(f"API source '{api_source_id}' not found for deletion.")
        return False

    def get_config_path(self) -> Path:
        """
        Returns the path to the configuration file managed by this instance.
        """
        return self.config_file