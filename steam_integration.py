class SteamIntegration:
    """Optional Steam boundary; the standalone build uses this no-op adapter."""

    available = False

    def initialize(self):
        return False

    def unlock_achievement(self, achievement_id):
        return False

    def set_stat(self, stat_id, value):
        return False

    def shutdown(self):
        return None
