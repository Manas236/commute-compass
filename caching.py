import json
import os

class CacheManager:
    def __init__(self, cache_type="json", cache_path="commute_compass_cache.json"):
        """
        Initializes the CacheManager.

        Args:
            cache_type (str): The type of cache to use. Currently, only 'json' is supported.
                              Defaults to 'json'.
            cache_path (str): The path to the cache file.
                              Defaults to 'commute_compass_cache.json'.
        """
        self.cache_type = cache_type.lower()
        self.cache_path = cache_path

        if self.cache_type != "json":
            raise ValueError(f"Unsupported cache type: {cache_type}. The only supported type is 'json'.")

        self._initialize_json()

    def _initialize_json(self):
        """Initializes the JSON cache file if it doesn't exist."""
        if not os.path.exists(self.cache_path):
            with open(self.cache_path, 'w') as f:
                json.dump({}, f)

    def get(self, endpoint):
        """
        Retrieves data from the cache for a given endpoint.

        Args:
            endpoint (str): The unique identifier for the cached data.

        Returns:
            dict or None: The cached data if found, otherwise None.
        """
        return self._get_json(endpoint)

    def _get_json(self, endpoint):
        """Retrieves data from the JSON cache."""
        try:
            with open(self.cache_path, 'r') as f:
                cache_data = json.load(f)
                return cache_data.get(endpoint)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            # If file not found or malformed, treat as an empty cache and return None.
            # Optionally, re-initialize an empty cache file here if preferred.
            print(f"Error reading or decoding JSON cache file '{self.cache_path}': {e}")
            return None
        except Exception as e:
            print(f"An unexpected error occurred reading JSON cache: {e}")
            return None

    def set(self, endpoint, data):
        """
        Stores data in the cache for a given endpoint.

        Args:
            endpoint (str): The unique identifier for the data.
            data (dict): The data to be cached.
        """
        self._set_json(endpoint, data)

    def _set_json(self, endpoint, data):
        """Stores data in the JSON cache."""
        try:
            with open(self.cache_path, 'r') as f:
                cache_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            # If file not found or malformed, start with an empty cache.
            cache_data = {}
        except Exception as e:
            print(f"An unexpected error occurred reading JSON cache before writing: {e}")
            return

        cache_data[endpoint] = data

        try:
            with open(self.cache_path, 'w') as f:
                json.dump(cache_data, f, indent=4)
        except IOError as e:
            print(f"Error writing to JSON cache file '{self.cache_path}': {e}")
        except Exception as e:
            print(f"An unexpected error occurred writing to JSON cache: {e}")

    def clear(self):
        """Clears all data from the cache."""
        self._clear_json()

    def _clear_json(self):
        """Clears all data from the JSON cache by overwriting with an empty object."""
        try:
            with open(self.cache_path, 'w') as f:
                json.dump({}, f)
        except IOError as e:
            print(f"Error clearing JSON cache file '{self.cache_path}': {e}")
        except Exception as e:
            print(f"An unexpected error occurred clearing JSON cache: {e}")

# Example Usage
if __name__ == "__main__":
    print("--- Testing JSON Cache ---")
    json_cache_manager = CacheManager(cache_type="json", cache_path="test_cache.json")
    test_endpoint_json = "/api/stops/12345/arrivals"
    test_data_json = {"stop_name": "Main Street Station", "arrivals": [{"line": "Bus 10", "time": "10:05"}]}

    json_cache_manager.set(test_endpoint_json, test_data_json)
    print(f"Set data for {test_endpoint_json} in JSON cache.")

    retrieved_data_json = json_cache_manager.get(test_endpoint_json)
    print(f"Retrieved data from JSON cache: {retrieved_data_json}")

    # Test setting again to ensure it overwrites
    updated_data_json = {"stop_name": "Main Street Station", "arrivals": [{"line": "Bus 10", "time": "10:10"}, {"line": "Bus 20", "time": "10:15"}]}
    json_cache_manager.set(test_endpoint_json, updated_data_json)
    print(f"Updated data for {test_endpoint_json} in JSON cache.")
    retrieved_data_json_updated = json_cache_manager.get(test_endpoint_json)
    print(f"Retrieved updated data from JSON cache: {retrieved_data_json_updated}")

    # Test clearing
    json_cache_manager.clear()
    print("Cleared JSON cache.")
    retrieved_data_json_after_clear = json_cache_manager.get(test_endpoint_json)
    print(f"Retrieved data from JSON cache after clear: {retrieved_data_json_after_clear}")

    # Clean up test file
    if os.path.exists("test_cache.json"):
        os.remove("test_cache.json")

    # Test unsupported cache type (should raise ValueError)
    try:
        print("\n--- Testing unsupported cache type (expecting error) ---")
        invalid_cache_manager = CacheManager(cache_type="sqlite", cache_path="invalid_cache.db")
    except ValueError as e:
        print(f"Caught expected error: {e}")