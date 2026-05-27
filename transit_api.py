import os
import requests
from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
import logging

# Set up basic logging for the module
logger = logging.getLogger(__name__)
# By default, handlers are not configured. The main application should configure them.
# For standalone testing, you might add:
# logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# --- Custom Exceptions ---
class TransitAPIError(Exception):
    """Base exception for Transit API operations."""
    pass

class APIConfigurationError(TransitAPIError):
    """Raised when API keys or configurations are missing."""
    pass

class APIRequestError(TransitAPIError):
    """Raised when an API request fails (e.g., network error, bad status code)."""
    def __init__(self, message: str, status_code: Optional[int] = None, response_text: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text

class InvalidStopError(TransitAPIError):
    """Raised when a specified stop ID is invalid or not found by the API."""
    pass

# --- Abstract Base Class for Transit API ---
class TransitAPI(ABC):
    """
    Abstract Base Class for public transit API interactions.
    Defines the common interface for fetching transit information.
    """

    @abstractmethod
    def get_arrivals(self, stop_id: str, line_id: Optional[str] = None, number_of_predictions: Optional[int] = None) -> List[Dict]:
        """
        Fetches real-time arrival predictions for a given transit stop.

        Args:
            stop_id: The unique identifier for the transit stop (e.g., Naptan ID for TFL).
            line_id: Optional. Filters predictions for a specific transit line (e.g., "victoria").
            number_of_predictions: Optional. Maximum number of predictions to return per stop/line.

        Returns:
            A list of dictionaries, each representing an arrival prediction.
            Predictions should be sorted by timeToStation (soonest first).
            Example structure (may vary slightly by concrete implementation):
            [
                {
                    "lineId": "victoria",
                    "lineName": "Victoria",
                    "destinationName": "Brixton",
                    "arrivalTime": "2023-10-27T10:30:00Z", # ISO 8601 format
                    "timeToStation": 120, # seconds
                    "platformName": "Southbound Platform 1",
                    "naptanId": "940ZZLVCR", # Stop ID
                    "vehicleId": "L001" # Unique vehicle identifier (if available)
                },
                ...
            ]
        Raises:
            APIRequestError: If there's an issue with the API request (e.g., network error, server error).
            InvalidStopError: If the stop_id is not valid or not found.
        """
        pass

    @abstractmethod
    def get_service_alerts(self, line_ids: Optional[List[str]] = None, mode_ids: Optional[List[str]] = None) -> List[Dict]:
        """
        Fetches service alerts and disruptions.

        Args:
            line_ids: Optional. Filters alerts for specific transit lines (e.g., ["victoria", "jubilee"]).
            mode_ids: Optional. Filters alerts for specific transport modes (e.g., ["tube", "bus"]).
                      If both line_ids and mode_ids are provided, line_ids typically takes precedence.

        Returns:
            A list of dictionaries, each representing a service alert.
            Example structure (may vary slightly by concrete implementation):
            [
                {
                    "id": "alert_123",
                    "lineId": "victoria",
                    "lineName": "Victoria",
                    "statusSeverity": "Severe Delays",
                    "reason": "Signal failure at Victoria station.",
                    "severityLevel": 10, # Numerical severity, higher is worse (if available)
                    "impact": "Minor delays between Victoria and Brixton.",
                    "created": "2023-10-27T10:00:00Z", # ISO 8601 format
                    "modified": "2023-10-27T10:15:00Z" # ISO 8601 format
                },
                ...
            ]
        Raises:
            APIRequestError: If there's an issue with the API request.
        """
        pass

    @abstractmethod
    def search_stops(self, query: str, modes: Optional[List[str]] = None, max_results: int = 10) -> List[Dict]:
        """
        Searches for transit stops by name or partial identifier.
        Useful for users to find the correct stop IDs for configuration.

        Args:
            query: The search string (e.g., "Victoria Station", "Piccadilly").
            modes: Optional. Filters search results by transport mode (e.g., ["tube", "bus"]).
            max_results: Maximum number of search results to return.

        Returns:
            A list of dictionaries, each representing a found stop point.
            Example structure (may vary slightly by concrete implementation):
            [
                {
                    "naptanId": "940ZZLVCR",
                    "commonName": "Victoria Station",
                    "indicator": "Platform 1", # e.g., 'Stop C', 'Platform 2'
                    "stopType": "NaptanMetroStation", # e.g., 'Tube', 'Bus Stop'
                    "modes": ["tube", "national-rail"], # Modes served by this stop
                    "lat": 51.4950,
                    "lon": -0.1437
                },
                ...
            ]
        Raises:
            APIRequestError: If there's an issue with the API request.
        """
        pass

# --- Concrete Implementation: London TFL API ---
class TFLAPI(TransitAPI):
    """
    Implementation of the TransitAPI for the Transport for London (TFL) API.
    Requires an App ID and App Key from TFL.
    """
    BASE_URL = "https://api.tfl.gov.uk"
    # Common TFL modes for fetching all alerts if no specific modes are given
    DEFAULT_TFL_MODES = "tube,dlr,overground,tflrail,bus,tram"

    def __init__(self, app_id: Optional[str] = None, app_key: Optional[str] = None):
        """
        Initializes the TFLAPI client.

        Args:
            app_id: Your TFL API App ID. If None, tries to load from TFL_APP_ID environment variable.
            app_key: Your TFL API App Key. If None, tries to load from TFL_APP_KEY environment variable.

        Raises:
            APIConfigurationError: If app_id or app_key are not provided and not found in environment variables.
        """
        self.app_id = app_id or os.getenv("TFL_APP_ID")
        self.app_key = app_key or os.getenv("TFL_APP_KEY")

        if not self.app_id or not self.app_key:
            raise APIConfigurationError(
                "TFL App ID and App Key must be provided or set as environment variables (TFL_APP_ID, TFL_APP_KEY)."
            )
        self.session = requests.Session()
        # All requests will automatically include app_id and app_key
        self.session.params.update({"app_id": self.app_id, "app_key": self.app_key})
        logger.info("TFLAPI initialized successfully.")

    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Any:
        """
        Internal method to make an authenticated request to the TFL API.

        Args:
            endpoint: The API endpoint (e.g., "/StopPoint/{id}/Arrivals").
            params: Optional dictionary of query parameters.

        Returns:
            The JSON response from the API.

        Raises:
            APIRequestError: If the request fails or returns a non-200 status code.
            InvalidStopError: Specifically for 404 on StopPoint related endpoints if the stop is not found.
        """
        url = f"{self.BASE_URL}{endpoint}"
        try:
            response = self.session.get(url, params=params, timeout=10) # 10 second timeout for requests
            response.raise_for_status() # Raises HTTPError for bad responses (4xx or 5xx)
            return response.json()
        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code
            # Special handling for 404 on StopPoint arrival requests
            if status_code == 404 and "StopPoint" in endpoint and "Arrivals" in endpoint:
                logger.warning(f"Stop ID might be invalid for endpoint {endpoint}. Status: {status_code}")
                raise InvalidStopError(f"Stop ID not found or invalid for endpoint: {endpoint}") from e
            logger.error(f"API request failed with status {status_code}: {e.response.text} for URL: {url}")
            raise APIRequestError(
                f"API request failed: {e.response.text}",
                status_code=status_code,
                response_text=e.response.text
            ) from e
        except requests.exceptions.ConnectionError as e:
            logger.error(f"Network connection error for URL: {url} - {e}")
            raise APIRequestError(f"Network connection error: {e}") from e
        except requests.exceptions.Timeout as e:
            logger.error(f"Request timed out for URL: {url} - {e}")
            raise APIRequestError(f"Request timed out: {e}") from e
        except requests.exceptions.RequestException as e:
            logger.error(f"An unexpected request error occurred for URL: {url} - {e}")
            raise APIRequestError(f"An unexpected request error occurred: {e}") from e
        except ValueError as e: # Catch JSON decoding errors
            # Log first 200 chars of response if JSON decoding fails
            response_text = getattr(response, 'text', 'No response text')
            logger.error(f"Failed to decode JSON response from URL: {url} - {e}. Response: {response_text[:200]}...")
            raise APIRequestError(f"Failed to decode JSON response: {e}") from e


    def get_arrivals(self, stop_id: str, line_id: Optional[str] = None, number_of_predictions: Optional[int] = None) -> List[Dict]:
        """
        Fetches real-time arrival predictions for a TFL stop.

        Args:
            stop_id: The TFL Naptan ID for the transit stop (e.g., "940ZZLVCR" for Victoria Station Tube).
            line_id: Optional. Filters predictions for a specific TFL line (e.g., "victoria", "piccadilly").
            number_of_predictions: Optional. Maximum number of predictions to return. Note: TFL API doesn't have
                                   a direct parameter for this, filtering happens client-side.

        Returns:
            A list of dictionaries, each representing an arrival prediction, sorted by `timeToStation`.
        Raises:
            APIRequestError: If there's an issue with the API request.
            InvalidStopError: If the stop_id is not valid.
        """
        endpoint = f"/StopPoint/{stop_id}/Arrivals"
        params = {} # No specific parameters for arrivals endpoint itself

        logger.debug(f"Fetching arrivals for stop_id: {stop_id}, line_id: {line_id}")
        data = self._make_request(endpoint, params=params)

        filtered_arrivals = []
        for arrival in data:
            # Filter by line_id if provided
            if line_id is None or arrival.get('lineId', '').lower() == line_id.lower():
                # Map TFL response to a more generic structure defined in the ABC
                filtered_arrivals.append({
                    "lineId": arrival.get("lineId"),
                    "lineName": arrival.get("lineName"),
                    "destinationName": arrival.get("destinationName"),
                    "arrivalTime": arrival.get("expectedArrival"), # ISO 8601
                    "timeToStation": arrival.get("timeToStation"), # in seconds
                    "platformName": arrival.get("platformName"),
                    "naptanId": arrival.get("naptanId"),
                    "stationName": arrival.get("stationName"), # TFL specific, useful
                    "vehicleId": arrival.get("vehicleId")
                })

        # Sort by timeToStation (soonest first)
        sorted_arrivals = sorted(filtered_arrivals, key=lambda x: x.get("timeToStation", float('inf')))

        # Apply number_of_predictions filter if specified
        if number_of_predictions is not None:
            sorted_arrivals = sorted_arrivals[:number_of_predictions]

        logger.info(f"Found {len(sorted_arrivals)} arrivals for stop_id: {stop_id}"
                    f"{f' on line {line_id}' if line_id else ''}.")
        return sorted_arrivals

    def get_service_alerts(self, line_ids: Optional[List[str]] = None, mode_ids: Optional[List[str]] = None) -> List[Dict]:
        """
        Fetches TFL service alerts and disruptions.

        Args:
            line_ids: Optional. Filters alerts for specific TFL lines (e.g., ["victoria", "jubilee"]).
                      If provided, these take precedence over `mode_ids`.
            mode_ids: Optional. Filters alerts for specific transport modes (e.g., ["tube", "bus", "dlr"]).
                      If both line_ids and mode_ids are provided, line_ids is used.

        Returns:
            A list of dictionaries, each representing a service alert.
        Raises:
            APIRequestError: If there's an issue with the API request.
        """
        if line_ids:
            # TFL can take comma-separated line IDs
            line_id_str = ",".join(line_ids)
            endpoint = f"/Line/{line_id_str}/Status"
            logger.debug(f"Fetching service alerts for lines: {line_ids}")
        elif mode_ids:
            # TFL can take comma-separated mode IDs
            mode_id_str = ",".join(mode_ids)
            endpoint = f"/Line/Mode/{mode_id_str}/Status"
            logger.debug(f"Fetching service alerts for modes: {mode_ids}")
        else:
            # Fetch all available line statuses for default TFL modes
            endpoint = f"/Line/Mode/{self.DEFAULT_TFL_MODES}/Status"
            logger.debug("Fetching all general service alerts for default modes.")

        data = self._make_request(endpoint)

        alerts = []
        for line_status in data:
            for status in line_status.get("lineStatuses", []):
                # Only include alerts that are not 'Good Service'
                if status.get("statusSeverityDescription", "").lower() != "good service":
                    alerts.append({
                        "id": status.get("id"),
                        "lineId": line_status.get("id"),
                        "lineName": line_status.get("name"),
                        "statusSeverity": status.get("statusSeverityDescription"),
                        "reason": status.get("reason"),
                        "severityLevel": status.get("statusSeverity"), # TFL's internal severity code
                        "impact": status.get("disruption", {}).get("description"), # TFL specific disruption description
                        "created": status.get("created"),
                        "modified": status.get("modified")
                    })
        logger.info(f"Found {len(alerts)} service alerts.")
        return alerts

    def search_stops(self, query: str, modes: Optional[List[str]] = None, max_results: int = 10) -> List[Dict]:
        """
        Searches for TFL transit stops by name or partial identifier.

        Args:
            query: The search string (e.g., "Victoria Station", "Piccadilly Circus").
            modes: Optional. Filters search results by TFL transport mode (e.g., ["tube", "bus", "dlr"]).
            max_results: Maximum number of search results to return.

        Returns:
            A list of dictionaries, each representing a found stop point.
        Raises:
            APIRequestError: If there's an issue with the API request.
        """
        endpoint = f"/StopPoint/Search/{query}"
        params = {}
        if modes:
            params["modes"] = ",".join(modes)

        logger.debug(f"Searching stops for query: '{query}', modes: {modes}")
        data = self._make_request(endpoint, params=params)

        stop_points = []
        # TFL returns a list of StopPoint objects under 'matches'
        for match in data.get("matches", []):
            if len(stop_points) >= max_results:
                break
            
            # Filter results to only include actual transit stop points, not general places or addresses.
            # TFL's 'modes' attribute is a good indicator for transit stops.
            # 'stopType' can also indicate a transit stop.
            if match.get("modes") or match.get("stopType") in [
                "NaptanMetroStation", "NaptanBusWayPoint", "NaptanRailStation",
                "NaptanTramStop", "NaptanFerryTerminal", "NaptanPublicTransportInterchange"
            ]:
                stop_points.append({
                    "naptanId": match.get("id"),
                    "commonName": match.get("name"),
                    "indicator": match.get("indicator"), # e.g., "Stop A", "Platform 1"
                    "stopType": match.get("stopType"), # TFL specific type of stop
                    "modes": match.get("modes", []), # List of modes this stop serves
                    "lat": match.get("lat"),
                    "lon": match.get("lon")
                })
        logger.info(f"Found {len(stop_points)} stops for query: '{query}'.")
        return stop_points