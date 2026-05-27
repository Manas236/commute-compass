import json
import os
import datetime

# --- Constants ---
CONFIG_FILE_NAME = "commute_compass_config.json"

# --- Exceptions ---
class CommuteCompassError(Exception):
    """Base exception for Commute Compass errors."""
    pass

class StopNotFoundError(CommuteCompassError):
    """Raised when a specified stop nickname is not found."""
    pass

class StopAlreadyExistsError(CommuteCompassError):
    """Raised when trying to add a stop with a nickname that already exists."""
    pass

class ConfigError(CommuteCompassError):
    """Raised for configuration-related errors."""
    pass

class APIError(CommuteCompassError):
    """Raised for issues during API communication or response processing."""
    pass

# --- Data Models ---

class TransitDataModel:
    """Base class for data models with to_dict/from_dict serialization."""
    def to_dict(self):
        """Converts the object to a dictionary."""
        raise NotImplementedError

    @classmethod
    def from_dict(cls, data):
        """Creates an object from a dictionary."""
        raise NotImplementedError

    def __repr__(self):
        # Provides a default representation for easy debugging
        attrs = ', '.join(f"{k}={getattr(self, k)!r}" for k in self.__dict__ if not k.startswith('_'))
        return f"{self.__class__.__name__}({attrs})"


class SavedStop(TransitDataModel):
    """Represents a user-configured saved transit stop."""
    def __init__(self, nickname: str, stop_id: str, stop_type: str = "unknown", route_ids: list = None):
        if not nickname:
            raise ValueError("Nickname cannot be empty.")
        if not stop_id:
            raise ValueError("Stop ID cannot be empty.")

        self.nickname = nickname
        self.stop_id = stop_id
        self.stop_type = stop_type # e.g., 'bus', 'tube', 'train'
        self.route_ids = route_ids if route_ids is not None else []

    def to_dict(self) -> dict:
        """Converts the SavedStop object to a dictionary for serialization."""
        return {
            "nickname": self.nickname,
            "stop_id": self.stop_id,
            "stop_type": self.stop_type,
            "route_ids": self.route_ids,
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Creates a SavedStop object from a dictionary."""
        if not isinstance(data, dict):
            raise TypeError("Input data for SavedStop.from_dict must be a dictionary.")
        required_keys = ["nickname", "stop_id"]
        if not all(key in data for key in required_keys):
            raise ValueError(f"Missing required keys in SavedStop data: {required_keys}. Got: {data.keys()}")
            
        return cls(
            nickname=data["nickname"],
            stop_id=data["stop_id"],
            stop_type=data.get("stop_type", "unknown"),
            route_ids=data.get("route_ids", []),
        )

    def __eq__(self, other):
        if not isinstance(other, SavedStop):
            return NotImplemented
        # Two saved stops are considered equal if they have the same nickname (which is unique)
        # or the same stop_id, depending on context. For configuration management, nickname is primary.
        return self.nickname == other.nickname 

    def __hash__(self):
        return hash(self.nickname) # Hash based on nickname for dict/set operations


class Prediction(TransitDataModel):
    """Represents a real-time arrival prediction."""
    def __init__(self, line_name: str, destination_name: str, expected_arrival: datetime.datetime,
                 time_to_station_seconds: int, platform_name: str = "N/A", vehicle_id: str = None,
                 stop_id: str = None, stop_name: str = None):
        
        if not all([line_name, destination_name, expected_arrival is not None, time_to_station_seconds is not None]):
            raise ValueError("Prediction requires line_name, destination_name, expected_arrival, and time_to_station_seconds.")

        self.line_name = line_name
        self.destination_name = destination_name
        self.expected_arrival = expected_arrival
        self.time_to_station_seconds = time_to_station_seconds
        self.platform_name = platform_name
        self.vehicle_id = vehicle_id
        self.stop_id = stop_id
        self.stop_name = stop_name

    def to_dict(self) -> dict:
        """Converts the Prediction object to a dictionary for serialization."""
        return {
            "line_name": self.line_name,
            "destination_name": self.destination_name,
            "expected_arrival": self.expected_arrival.isoformat() if self.expected_arrival else None,
            "time_to_station_seconds": self.time_to_station_seconds,
            "platform_name": self.platform_name,
            "vehicle_id": self.vehicle_id,
            "stop_id": self.stop_id,
            "stop_name": self.stop_name,
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Creates a Prediction object from a dictionary."""
        if not isinstance(data, dict):
            raise TypeError("Input data for Prediction.from_dict must be a dictionary.")
        required_keys = ["line_name", "destination_name", "expected_arrival", "time_to_station_seconds"]
        if not all(key in data for key in required_keys):
            raise ValueError(f"Missing required keys in Prediction data: {required_keys}. Got: {data.keys()}")

        expected_arrival_str = data.get("expected_arrival")
        expected_arrival_dt = None
        if expected_arrival_str:
            try:
                expected_arrival_dt = datetime.datetime.fromisoformat(expected_arrival_str)
            except ValueError:
                # Log or handle malformed datetime strings gracefully
                print(f"Warning: Could not parse expected_arrival datetime '{expected_arrival_str}'")
                pass # Continue with None if parsing fails
        
        return cls(
            line_name=data["line_name"],
            destination_name=data["destination_name"],
            expected_arrival=expected_arrival_dt,
            time_to_station_seconds=data["time_to_station_seconds"],
            platform_name=data.get("platform_name", "N/A"),
            vehicle_id=data.get("vehicle_id"),
            stop_id=data.get("stop_id"),
            stop_name=data.get("stop_name"),
        )


class Alert(TransitDataModel):
    """Represents a service alert or disruption."""
    def __init__(self, message: str, severity: str = "info", affected_lines: list = None,
                 affected_stops: list = None, alert_id: str = None, updated_time: datetime.datetime = None):
        if not message:
            raise ValueError("Alert message cannot be empty.")
            
        self.message = message
        self.severity = severity # e.g., 'info', 'warning', 'critical'
        self.affected_lines = affected_lines if affected_lines is not None else []
        self.affected_stops = affected_stops if affected_stops is not None else []
        self.alert_id = alert_id
        self.updated_time = updated_time

    def to_dict(self) -> dict:
        """Converts the Alert object to a dictionary for serialization."""
        return {
            "message": self.message,
            "severity": self.severity,
            "affected_lines": self.affected_lines,
            "affected_stops": self.affected_stops,
            "alert_id": self.alert_id,
            "updated_time": self.updated_time.isoformat() if self.updated_time else None,
        }

    @classmethod
    def from_dict(cls, data: dict):
        """Creates an Alert object from a dictionary."""
        if not isinstance(data, dict):
            raise TypeError("Input data for Alert.from_dict must be a dictionary.")
        if "message" not in data:
            raise ValueError("Missing 'message' key in Alert data.")

        updated_time_str = data.get("updated_time")
        updated_time_dt = None
        if updated_time_str:
            try:
                updated_time_dt = datetime.datetime.fromisoformat(updated_time_str)
            except ValueError:
                print(f"Warning: Could not parse updated_time datetime '{updated_time_str}'")
                pass
        
        return cls(
            message=data["message"],
            severity=data.get("severity", "info"),
            affected_lines=data.get("affected_lines", []),
            affected_stops=data.get("affected_stops", []),
            alert_id=data.get("alert_id"),
            updated_time=updated_time_dt,
        )


# --- Configuration Manager ---

class ConfigManager:
    """
    Manages loading, saving, and querying user configuration data for saved stops.
    Configurations are stored in a JSON file.
    """
    def __init__(self, config_filepath: str = None):
        self.config_filepath = config_filepath if config_filepath else os.path.join(os.path.expanduser("~"), CONFIG_FILE_NAME)
        self._saved_stops: dict[str, SavedStop] = {} # Dict for O(1) lookup by nickname
        self.load_config()

    def _load_config_from_file(self) -> dict:
        """Loads raw configuration dictionary from file."""
        if not os.path.exists(self.config_filepath):
            return {"saved_stops": []} # Return empty structure if file doesn't exist
        try:
            with open(self.config_filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigError(f"Error decoding config file '{self.config_filepath}': {e}. Please check file integrity.")
        except IOError as e:
            raise ConfigError(f"Error reading config file '{self.config_filepath}': {e}")

    def _save_config_to_file(self, config_data: dict):
        """Saves raw configuration dictionary to file."""
        try:
            # Ensure the directory exists
            os.makedirs(os.path.dirname(self.config_filepath), exist_ok=True)
            with open(self.config_filepath, "w", encoding="utf-8") as f:
                json.dump(config_data, f, indent=4)
        except IOError as e:
            raise ConfigError(f"Error writing config file '{self.config_filepath}': {e}")

    def load_config(self):
        """Loads saved stops from the configuration file into memory."""
        raw_config = self._load_config_from_file()
        self._saved_stops = {}
        for stop_data in raw_config.get("saved_stops", []):
            try:
                saved_stop = SavedStop.from_dict(stop_data)
                if saved_stop.nickname in self._saved_stops:
                    print(f"Warning: Duplicate nickname '{saved_stop.nickname}' found in config. Skipping duplicate entry: {stop_data}")
                    continue
                self._saved_stops[saved_stop.nickname] = saved_stop
            except (KeyError, ValueError, TypeError) as e:
                print(f"Warning: Skipping malformed saved stop entry in config: {stop_data} - Error: {e}")
        
    def save_config(self):
        """Saves the current state of saved stops from memory to the configuration file."""
        config_data = {
            "saved_stops": [stop.to_dict() for stop in self._saved_stops.values()]
        }
        self._save_config_to_file(config_data)

    def add_stop(self, saved_stop: SavedStop):
        """Adds a new saved stop to the configuration."""
        if not isinstance(saved_stop, SavedStop):
            raise TypeError("Expected an instance of SavedStop.")
        if saved_stop.nickname in self._saved_stops:
            raise StopAlreadyExistsError(f"Stop with nickname '{saved_stop.nickname}' already exists.")
        self._saved_stops[saved_stop.nickname] = saved_stop
        self.save_config()

    def get_stop(self, nickname: str) -> SavedStop:
        """Retrieves a saved stop by its nickname."""
        stop = self._saved_stops.get(nickname)
        if not stop:
            raise StopNotFoundError(f"Stop with nickname '{nickname}' not found.")
        return stop

    def list_stops(self) -> list[SavedStop]:
        """Returns a list of all saved stops."""
        return sorted(list(self._saved_stops.values()), key=lambda s: s.nickname.lower())

    def remove_stop(self, nickname: str):
        """Removes a saved stop by its nickname."""
        if nickname not in self._saved_stops:
            raise StopNotFoundError(f"Stop with nickname '{nickname}' not found.")
        del self._saved_stops[nickname]
        self.save_config()

    def update_stop(self, nickname: str, new_stop_id: str = None, new_stop_type: str = None, new_route_ids: list = None):
        """Updates an existing saved stop's properties."""
        saved_stop = self.get_stop(nickname) # This will raise StopNotFoundError if not found
        
        changed = False
        if new_stop_id is not None and saved_stop.stop_id != new_stop_id:
            saved_stop.stop_id = new_stop_id
            changed = True
        if new_stop_type is not None and saved_stop.stop_type != new_stop_type:
            saved_stop.stop_type = new_stop_type
            changed = True
        if new_route_ids is not None and saved_stop.route_ids != new_route_ids:
            saved_stop.route_ids = new_route_ids
            changed = True
        
        if changed:
            self.save_config()
        return saved_stop


# --- API Client Interface (Abstract Definition) ---

class TransitAPIClient:
    """
    Abstract base class/interface for a public transit API client.
    Concrete implementations will provide actual API calls to a specific transit network.
    This class defines the expected methods for any API client used by CommuteCompass.
    """
    def get_stop_info(self, stop_id: str) -> dict:
        """
        Fetches basic information for a given stop ID.
        Returns a dictionary with stop details (e.g., {'name': '...', 'id': '...', 'type': '...'}).
        Raises APIError if the stop is not found or on API issues.
        """
        raise NotImplementedError("Subclasses must implement get_stop_info()")

    def get_predictions(self, stop_id: str, route_ids: list = None) -> list[Prediction]:
        """
        Fetches real-time arrival predictions for a given stop ID, optionally filtered by routes.
        Returns a list of Prediction objects.
        Raises APIError on API issues.
        """
        raise NotImplementedError("Subclasses must implement get_predictions()")

    def get_alerts(self, stop_id: str = None) -> list[Alert]:
        """
        Fetches service alerts. If stop_id is provided, fetches alerts relevant to that specific stop.
        Otherwise, fetches general system-wide alerts.
        Returns a list of Alert objects.
        Raises APIError on API issues.
        """
        raise NotImplementedError("Subclasses must implement get_alerts()")


# --- Core Logic / Commute Compass ---

class CommuteCompass:
    """
    The main orchestrator for Commute Compass,
    managing user configurations via ConfigManager and interacting with a TransitAPIClient.
    """
    def __init__(self, api_client: TransitAPIClient, config_filepath: str = None):
        # Validate that the provided api_client conforms to the TransitAPIClient interface
        required_methods = ['get_stop_info', 'get_predictions', 'get_alerts']
        for method in required_methods:
            if not hasattr(api_client, method) or not callable(getattr(api_client, method)):
                raise TypeError(
                    f"Provided api_client does not implement the '{method}' method or it is not callable. "
                    f"It must conform to the TransitAPIClient interface."
                )

        self.api_client = api_client
        self.config_manager = ConfigManager(config_filepath)

    def add_stop(self, stop_id: str, nickname: str, stop_type: str = "unknown", route_ids: list = None) -> SavedStop:
        """
        Adds a new transit stop to the user's saved configuration.
        A basic attempt is made to validate the stop_id via the API for better user experience.
        """
        if self.config_manager._saved_stops.get(nickname): # Check internal dict for efficiency
            raise StopAlreadyExistsError(f"Nickname '{nickname}' already in use. Please choose a different one.")
        
        # Attempt to validate stop_id and potentially infer stop_type from API
        try:
            stop_info = self.api_client.get_stop_info(stop_id)
            if stop_type == "unknown" and stop_info.get("type"):
                stop_type = stop_info["type"]
            # Optionally, further checks like if stop_info is empty or malformed could go here
            if not stop_info: # If API client returns empty dict for valid ID, consider it invalid
                 raise APIError(f"API returned no information for stop ID '{stop_id}'. It might be invalid.")
        except APIError as e:
            # Decide whether to raise an error or allow adding it anyway
            # For robustness, we allow saving if API fails, but inform the user.
            print(f"Warning: Could not fetch info for stop ID '{stop_id}' (API error: {e}). Adding stop without full validation.")
        
        saved_stop = SavedStop(nickname=nickname, stop_id=stop_id, stop_type=stop_type, route_ids=route_ids)
        self.config_manager.add_stop(saved_stop)
        return saved_stop

    def remove_stop(self, nickname: str):
        """Removes a saved stop by its nickname."""
        self.config_manager.remove_stop(nickname)

    def list_stops(self) -> list[SavedStop]:
        """Returns a list of all user-configured saved stops."""
        return self.config_manager.list_stops()

    def get_predictions(self, nickname: str) -> tuple[SavedStop, list[Prediction]]:
        """
        Fetches real-time predictions for a specified saved stop.
        Returns the SavedStop object and a list of Prediction objects.
        Raises StopNotFoundError if nickname is invalid, or APIError on API issues.
        """
        saved_stop = self.config_manager.get_stop(nickname) # This handles StopNotFoundError
        predictions = self.api_client.get_predictions(saved_stop.stop_id, saved_stop.route_ids)
        return saved_stop, predictions

    def get_all_alerts(self, filter_by_stops: bool = True) -> list[Alert]:
        """
        Fetches service alerts. If `filter_by_stops` is True, it attempts to fetch alerts
        relevant to each of the user's saved stops (if the API supports stop-specific alerts).
        Otherwise, it fetches general system-wide alerts.
        Deduplicates alerts if multiple stops return the same alert.
        """
        if filter_by_stops:
            all_alerts: dict[str, Alert] = {} # Use dict to deduplicate by alert_id or a hash of message
            for saved_stop in self.config_manager.list_stops():
                try:
                    stop_alerts = self.api_client.get_alerts(saved_stop.stop_id)
                    for alert in stop_alerts:
                        # Use alert_id for robust deduplication if available, otherwise fallback to message hash
                        key = alert.alert_id if alert.alert_id else hash(alert.message) 
                        all_alerts[str(key)] = alert # Ensure key is string for dict
                except APIError as e:
                    print(f"Warning: Could not fetch alerts for stop '{saved_stop.nickname}' ({saved_stop.stop_id}): {e}")
            return list(all_alerts.values())
        else:
            return self.api_client.get_alerts()

    def get_stop_details(self, stop_id: str) -> dict:
        """
        Fetches detailed information about a raw stop ID from the API.
        Useful for searching/validation before adding a stop.
        Raises APIError on API issues or if stop_id is invalid.
        """
        return self.api_client.get_stop_info(stop_id)