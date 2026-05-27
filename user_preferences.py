import json
import os

class UserPreferences:
    """
    Manages user preferences for the Commute Compass application.

    User preferences include saved transit stops and routes, which are stored
    locally in a JSON file. This class provides methods to load, save,
    add, and retrieve these preferences.
    """

    def __init__(self, preferences_file="user_preferences.json"):
        """
        Initializes the UserPreferences object.

        Args:
            preferences_file (str): The path to the JSON file where user
                                     preferences will be stored.
                                     Defaults to "user_preferences.json".
        """
        self.preferences_file = preferences_file
        self.preferences = self._load_preferences()

    def _load_preferences(self):
        """
        Loads user preferences from the JSON file.

        If the file does not exist, an empty dictionary is returned.

        Returns:
            dict: A dictionary containing the user's saved preferences.
        """
        if os.path.exists(self.preferences_file):
            try:
                with open(self.preferences_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Error loading preferences from {self.preferences_file}: {e}")
                return {}
        else:
            return {}

    def save_preferences(self):
        """
        Saves the current user preferences to the JSON file.
        """
        try:
            with open(self.preferences_file, 'w') as f:
                json.dump(self.preferences, f, indent=4)
        except IOError as e:
            print(f"Error saving preferences to {self.preferences_file}: {e}")

    def add_stop(self, nickname, stop_id, line_name, platform=None):
        """
        Adds a new transit stop to the user's preferences.

        Args:
            nickname (str): A custom, human-readable name for the stop (e.g., "Home").
            stop_id (str): The unique identifier for the transit stop (e.g., TFL stop code).
            line_name (str): The name of the transit line (e.g., "Piccadilly Line").
            platform (str, optional): The specific platform for the stop, if applicable.
                                      Defaults to None.
        """
        if "stops" not in self.preferences:
            self.preferences["stops"] = {}

        if nickname in self.preferences["stops"]:
            print(f"Warning: Stop with nickname '{nickname}' already exists. Overwriting.")

        self.preferences["stops"][nickname] = {
            "stop_id": stop_id,
            "line_name": line_name,
            "platform": platform
        }
        self.save_preferences()
        print(f"Stop '{nickname}' added successfully.")

    def get_all_stops(self):
        """
        Retrieves all saved transit stops.

        Returns:
            dict: A dictionary where keys are nicknames and values are stop details,
                  or an empty dictionary if no stops are saved.
        """
        return self.preferences.get("stops", {})

    def get_stop_details(self, nickname):
        """
        Retrieves the details for a specific saved transit stop.

        Args:
            nickname (str): The nickname of the stop to retrieve details for.

        Returns:
            dict or None: A dictionary containing the stop's details (stop_id, line_name, platform)
                          if the nickname is found, otherwise None.
        """
        return self.preferences.get("stops", {}).get(nickname)

    def remove_stop(self, nickname):
        """
        Removes a saved transit stop from the user's preferences.

        Args:
            nickname (str): The nickname of the stop to remove.

        Returns:
            bool: True if the stop was successfully removed, False otherwise.
        """
        if "stops" in self.preferences and nickname in self.preferences["stops"]:
            del self.preferences["stops"][nickname]
            self.save_preferences()
            print(f"Stop '{nickname}' removed successfully.")
            return True
        else:
            print(f"Error: Stop with nickname '{nickname}' not found.")
            return False

    def add_route(self, nickname, origin_stop_nickname, destination_stop_nickname, line_name):
        """
        Adds a new transit route to the user's preferences.

        Args:
            nickname (str): A custom, human-readable name for the route (e.g., "Work Commute").
            origin_stop_nickname (str): The nickname of the origin stop.
            destination_stop_nickname (str): The nickname of the destination stop.
            line_name (str): The name of the transit line used for this route.
        """
        if "routes" not in self.preferences:
            self.preferences["routes"] = {}

        if nickname in self.preferences["routes"]:
            print(f"Warning: Route with nickname '{nickname}' already exists. Overwriting.")

        # Basic validation to ensure origin and destination stops exist
        if origin_stop_nickname not in self.get_all_stops():
            print(f"Error: Origin stop '{origin_stop_nickname}' not found in your saved stops.")
            return
        if destination_stop_nickname not in self.get_all_stops():
            print(f"Error: Destination stop '{destination_stop_nickname}' not found in your saved stops.")
            return

        self.preferences["routes"][nickname] = {
            "origin_stop": origin_stop_nickname,
            "destination_stop": destination_stop_nickname,
            "line_name": line_name
        }
        self.save_preferences()
        print(f"Route '{nickname}' added successfully.")

    def get_all_routes(self):
        """
        Retrieves all saved transit routes.

        Returns:
            dict: A dictionary where keys are route nicknames and values are route details,
                  or an empty dictionary if no routes are saved.
        """
        return self.preferences.get("routes", {})

    def get_route_details(self, nickname):
        """
        Retrieves the details for a specific saved transit route.

        Args:
            nickname (str): The nickname of the route to retrieve details for.

        Returns:
            dict or None: A dictionary containing the route's details (origin_stop, destination_stop, line_name)
                          if the nickname is found, otherwise None.
        """
        return self.preferences.get("routes", {}).get(nickname)

    def remove_route(self, nickname):
        """
        Removes a saved transit route from the user's preferences.

        Args:
            nickname (str): The nickname of the route to remove.

        Returns:
            bool: True if the route was successfully removed, False otherwise.
        """
        if "routes" in self.preferences and nickname in self.preferences["routes"]:
            del self.preferences["routes"][nickname]
            self.save_preferences()
            print(f"Route '{nickname}' removed successfully.")
            return True
        else:
            print(f"Error: Route with nickname '{nickname}' not found.")
            return False

    def get_api_config(self):
        """
        Retrieves the API configuration from preferences.

        Returns:
            dict: A dictionary containing API configuration, or an empty dictionary if not set.
        """
        return self.preferences.get("api_config", {})

    def set_api_config(self, api_url, api_key=None, api_name=None):
        """
        Sets or updates the API configuration.

        Args:
            api_url (str): The base URL of the public transit API.
            api_key (str, optional): The API key, if required. Defaults to None.
            api_name (str, optional): A human-readable name for the API (e.g., "TFL", "MTA"). Defaults to None.
        """
        self.preferences["api_config"] = {
            "api_url": api_url,
            "api_key": api_key,
            "api_name": api_name
        }
        self.save_preferences()
        print("API configuration updated.")

    def clear_all_preferences(self):
        """
        Clears all user preferences, effectively resetting the configuration.
        """
        self.preferences = {}
        self.save_preferences()
        print("All user preferences have been cleared.")