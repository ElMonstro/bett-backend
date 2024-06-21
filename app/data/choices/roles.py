import enum


class Roles(enum.Enum):
    """RolesChoices is an enumeration of possible user roles within the system.

    This enum defines a set of predefined roles that can be assigned to users to
    distinguish between different levels of access or capabilities. These roles
    are used throughout the application to enforce access controls, customize
    user experiences based on role, and manage permissions dynamically.

    Attributes:
        SYSTEM_USER (str): Represents a system user with elevated permissions, often
            used for background tasks and system operations.
        PLAYER (str): Represents a player or end-user who interacts with the application's
            gaming or service features.
        ADMINISTRATOR (str): Represents an administrative user with access to manage
            and configure the application settings and user accounts.
        API_USER (str): Represents an API user, which may be an external system or
            service that interacts with the application programmatically.
    """

    SYSTEM_USER = "SYSTEM-ROLE"
    PLAYER = "PLAYER-ROLE"
    ADMINISTRATOR = "ADMINISTRATOR-ROLE"
    API_USER = "API-ROLE"
