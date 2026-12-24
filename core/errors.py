class AdForgeError(Exception):
    def __init__(self, message: str, action: str | None = None):
        self.message = message
        self.action = action
        full = message
        if action:
            full += f"\nACTION: {action}"
        super().__init__(full)

class ConfigError(AdForgeError):
    pass

class ValidationError(AdForgeError):
    pass
