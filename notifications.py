import json
from pathlib import Path
from plyer import notification

def get_config_path():
    """
    Determines the configuration file path.
    Creates the directory if it doesn't exist.
    """
    config_dir = Path.home() / ".commute_compass"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir / "notifications.json"

def load_notification_settings():
    """
    Loads notification settings from the configuration file.
    Returns a dictionary with notification settings.
    """
    config_path = get_config_path()
    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading notification settings: {e}. Using default settings.")
            return {"enabled": True, "title_prefix": "Commute Compass"}
    else:
        return {"enabled": True, "title_prefix": "Commute Compass"}

def save_notification_settings(settings):
    """
    Saves notification settings to the configuration file.
    """
    config_path = get_config_path()
    try:
        with open(config_path, 'w') as f:
            json.dump(settings, f, indent=4)
    except IOError as e:
        print(f"Error saving notification settings: {e}")

def send_notification(message, title=None):
    """
    Sends a desktop notification using plyer.

    Args:
        message (str): The main content of the notification.
        title (str, optional): The title of the notification.
                               If None, a default title is used.
    """
    settings = load_notification_settings()
    if not settings.get("enabled", True):
        return

    if title is None:
        title = settings.get("title_prefix", "Commute Compass")

    try:
        notification.notify(
            title=title,
            message=message,
            app_name="Commute Compass"
        )
    except Exception as e:
        print(f"Failed to send notification: {e}")

if __name__ == '__main__':
    # Example usage:
    # To test, you might need to run this script in an environment
    # where plyer can access the notification system.

    # Load and print current settings
    print("Current notification settings:")
    current_settings = load_notification_settings()
    print(current_settings)

    # Send a test notification
    print("\nSending a test notification...")
    send_notification("Your next train to Downtown is arriving in 5 minutes.")

    # Send another test notification with a custom title
    print("Sending another test notification with a custom title...")
    send_notification("Service disruption on the Blue Line.", title="ALERT")

    # Modify settings (example: disable notifications)
    print("\nDisabling notifications...")
    modified_settings = current_settings.copy()
    modified_settings["enabled"] = False
    save_notification_settings(modified_settings)
    print("Notification settings updated.")

    # Try sending a notification after disabling
    print("Attempting to send a notification after disabling (should not appear)...")
    send_notification("This message should not appear as notifications are disabled.")

    # Re-enable notifications and save
    print("\nRe-enabling notifications...")
    modified_settings["enabled"] = True
    save_notification_settings(modified_settings)
    print("Notification settings updated.")

    # Send a test notification again
    print("Sending a test notification after re-enabling...")
    send_notification("Welcome back! Notifications are now active.")

    # Clean up by removing the test config file if it exists (optional)
    # test_config_path = get_config_path()
    # if test_config_path.exists():
    #     try:
    #         test_config_path.unlink()
    #         print("\nCleaned up test configuration file.")
    #     except IOError as e:
    #         print(f"Error cleaning up test config file: {e}")